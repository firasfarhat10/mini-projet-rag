"""Orchestrateur multi-agents avec LangGraph : planification, délégation, synthèse, réflexion."""
import re
import sys
import uuid
from typing import Annotated, TypedDict

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.types import Send

from agent.agents import AGENTS
from agent.config import MAX_ITERATIONS, RECURSION_LIMIT, call_llm
from agent.guardrails import (REFUSAL_NOT_FOUND, REFUSAL_OUT_OF_SCOPE, check_input,
                              check_output)

PREFIXES = {"documents": "D", "sql": "S", "web": "W"}


def add_or_reset(old, new):
    """Accumule une liste pendant une question ; ["reset", ...] la vide pour la suivante."""
    if new and new[0] == "reset":
        return list(new[1:])
    return (old or []) + new


class AgentState(TypedDict, total=False):
    messages: Annotated[list, add_messages]      # mémoire conversationnelle
    question: str
    standalone_question: str
    tasks: list
    results: Annotated[list, add_or_reset]       # sorties des agents
    trace: Annotated[list, add_or_reset]         # actions et observations
    metrics: Annotated[list, add_or_reset]       # tokens et durée de chaque appel LLM
    iteration: int
    draft: str
    missing: str
    answer: str
    sources: list
    stop: bool
    allowed_agents: list                        # agents autorisés (ex. documents seuls)


AGENT_DESCRIPTIONS = {
    "documents": ('- "documents" : guides officiels ANSSI et Cybermalveillance.gouv.fr (bonnes '
                  "pratiques, réflexes face au hameçonnage et aux rançongiciels, sauvegardes, "
                  "mots de passe...)."),
    "sql": ('- "sql" : base de données fictive de 12 PME (secteur, ville, employés), de leurs '
            "incidents (type, date, gravité, coût, rançon payée, jours d'arrêt) et de leurs "
            "mesures de sécurité."),
    "web": '- "web" : recherche Internet pour l\'actualité, les chiffres récents ou ce qui manque ailleurs.',
}

ORCHESTRATOR_PROMPT = """Tu es l'orchestrateur d'un assistant de cybersécurité pour TPE/PME.
Tu délègues aux agents spécialisés suivants (et à aucun autre) :
{agents}
Règles :
1. Si la question ne concerne pas la cybersécurité ou ces données, mets "in_scope" à false.
2. Réécris la question pour qu'elle soit compréhensible seule, grâce à l'historique.
   Résous chaque référence (« ces entreprises », « celle-ci », « et pour... ») en reprenant
   EXACTEMENT les critères de l'échange précédent. Exemple : après « Combien d'incidents de
   type rançongiciel ? », la question « Lesquelles de ces entreprises ont un antivirus ? »
   devient « Parmi les entreprises ayant subi un rançongiciel, lesquelles ont un antivirus ? ».
3. Choisis le minimum d'agents utiles et donne à chacun une tâche précise, en français,
   qui reprend tous les critères de la question reformulée. Pour l'agent "web", la tâche
   est directement une requête de moteur de recherche courte (4 à 8 mots-clés).
4. Si des résultats précédents existent, ne demande que ce qui manque encore.
Réponds uniquement en JSON :
{"in_scope": true, "standalone_question": "...", "tasks": [{"agent": "documents", "task": "..."}]}"""

SYNTHESIS_PROMPT = """Tu rédiges la réponse finale d'un assistant de cybersécurité pour TPE/PME.
Utilise UNIQUEMENT les résultats des agents. Réponds en français, de façon claire et concise.
OBLIGATOIRE : chaque phrase qui donne une information se termine par l'étiquette de sa
source entre crochets, recopiée des résultats des agents : [D1], [S1], [W2]...
Exemple : « La base fictive contient 6 rançongiciels [S1]. L'ANSSI recommande la règle 3-2-1 [D2]. »
Une réponse sans étiquette est refusée. Précise que la base SQL est fictive si tu l'utilises.
N'ajoute AUCUNE information absente des résultats des agents (pas de connaissance personnelle,
pas d'exemple inventé). Une étiquette [S..] ne peut citer que l'agent sql, [D..] l'agent
documents et [W..] l'agent web. Si un agent n'a rien trouvé, dis-le au lieu de compléter.
Si une partie de la question n'est pas couverte, mets "complete" à false et décris ce qui manque.
Réponds uniquement en JSON : {"answer": "...", "complete": true, "missing": ""}"""

REFLECTION_PROMPT = """Tu es le vérificateur (Reflection) d'un assistant de cybersécurité.
Compare la réponse proposée aux résultats des agents :
- chaque affirmation figure-t-elle VRAIMENT dans le résultat de l'agent dont l'étiquette est
  citée ? [S..] = agent sql, [D..] = agent documents, [W..] = agent web. Une information
  qui n'apparaît dans aucun résultat est une hallucination : supprime-la (verdict "corrected").
- les étiquettes sont-elles présentes ? S'il en manque, ajoute-les (verdict "corrected").
- la réponse présente-t-elle une donnée comme ce qu'elle n'est pas (par exemple un coût
  présenté comme un chiffre d'affaires) ? Corrige-la.
- y a-t-il une erreur, une invention ou une citation incorrecte ?
- la réponse traite-t-elle vraiment la question ?
"verdict" : "ok" si tout est juste ; "corrected" si tu corriges la réponse (supprime ce qui
n'est pas appuyé, garde les étiquettes) ; "insufficient" si les résultats ne permettent pas
de répondre (alors indique dans "missing" ce qu'il faudrait chercher).
Réponds uniquement en JSON : {"verdict": "ok", "answer": "...", "missing": ""}"""


def _history(state, n=6):
    lines = [f"{'Utilisateur' if m.type == 'human' else 'Assistant'} : {m.content[:400]}"
             for m in state.get("messages", [])[-n - 1:-1]]
    return "\n".join(lines) or "(aucun)"


def _results_text(results):
    return "\n\n".join(
        f"### Agent {r['agent']} ({r['status']}) - tâche : {r['task']}\n{r['answer']}"
        for r in results) or "(aucun)"


def guard_input(state):
    """Garde-fou d'entrée : vide l'état de la question précédente et filtre la demande."""
    question = state["messages"][-1].content
    ok, reason = check_input(question)
    reset = {"question": question, "results": ["reset"], "trace": ["reset"], "metrics": ["reset"],
             "iteration": 0, "draft": "", "missing": "", "sources": [], "tasks": [], "stop": False}
    if not ok:
        return {**reset, "answer": reason, "stop": True,
                "trace": ["reset", f"Garde-fou d'entrée : demande refusée ({reason})"]}
    return {**reset, "answer": ""}


def orchestrator(state):
    """Le LLM choisit les agents à appeler et leur confie une tâche."""
    iteration = state.get("iteration", 0) + 1
    user = (f"Historique :\n{_history(state)}\n\nQuestion : {state['question']}\n\n"
            f"Résultats déjà obtenus :\n{_results_text(state.get('results', []))}\n\n"
            f"Information manquante signalée : {state.get('missing') or '(rien)'}")
    try:
        allowed = state.get("allowed_agents") or list(AGENTS)
        prompt = ORCHESTRATOR_PROMPT.replace(
            "{agents}", "\n".join(AGENT_DESCRIPTIONS[a] for a in allowed))
        plan, metric = call_llm("orchestrateur", prompt, user)
        metrics = [metric]
    except Exception as error:  # plan illisible : repli sur l'agent documents
        plan, metrics = {"in_scope": True, "tasks": [{"agent": "documents", "task": state["question"]}],
                         "standalone_question": state["question"]}, []
        trace = [f"Orchestrateur : erreur ({error}), repli sur l'agent documents"]
    else:
        trace = []
    if not plan.get("in_scope", True):
        return {"iteration": iteration, "answer": REFUSAL_OUT_OF_SCOPE, "stop": True,
                "metrics": metrics, "trace": trace + ["Orchestrateur : demande hors périmètre"]}
    allowed = state.get("allowed_agents") or list(AGENTS)
    tasks = [t for t in plan.get("tasks", []) if t.get("agent") in allowed and t.get("task")]
    trace.append(f"Orchestrateur (tour {iteration}) : question reformulée « "
                 f"{plan.get('standalone_question', state['question'])} » ; délégation -> "
                 + (", ".join(f"{t['agent']} : {t['task']}" for t in tasks) or "aucun agent"))
    return {"iteration": iteration, "tasks": tasks, "metrics": metrics, "trace": trace,
            "standalone_question": plan.get("standalone_question") or state["question"]}


def route_after_orchestrator(state):
    """Délégation : envoie chaque tâche à son agent, en parallèle (API Send)."""
    if state.get("stop"):
        return "finalize"
    if not state.get("tasks"):
        return "synthesizer"
    counts = {name: sum(len(r["sources"]) for r in state.get("results", []) if r["agent"] == name)
              for name in AGENTS}
    return [Send(f"{t['agent']}_agent", {"task": t["task"], "offset": counts[t["agent"]]})
            for t in state["tasks"]]


def make_agent_node(name):
    def node(payload):
        try:
            result = AGENTS[name](payload["task"], payload["offset"])
        except Exception as error:  # dernier filet : un agent ne fait jamais planter le graphe
            result = {"agent": name, "task": payload["task"], "status": "error",
                      "answer": f"Erreur : {error}", "sources": [], "steps": [], "metrics": []}
        trace = [f"Agent {name} : {step}" for step in result["steps"]]
        trace.append(f"Agent {name} : statut {result['status']}")
        return {"results": [result], "trace": trace, "metrics": result["metrics"]}
    node.__name__ = f"{name}_agent"
    return node


def synthesizer(state):
    """Combine les résultats des agents en une réponse sourcée."""
    results = state.get("results", [])
    if not any(r["status"] in ("ok", "insufficient") for r in results):
        # les agents ont déjà reformulé ou corrigé eux-mêmes : on ne relance pas un tour inutile
        return {"draft": "", "missing": "",
                "trace": ["Synthèse : aucun agent n'a trouvé d'information"]}
    user = f"Question : {state['standalone_question']}\n\nRésultats des agents :\n{_results_text(results)}"
    try:
        data, metric = call_llm("synthese", SYNTHESIS_PROMPT, user)
    except Exception as error:
        return {"draft": "", "missing": "", "trace": [f"Synthèse : erreur ({error})"]}
    complete = data.get("complete", True)
    return {"draft": data.get("answer", ""), "missing": "" if complete else data.get("missing", ""),
            "metrics": [metric],
            "trace": [f"Synthèse : {'complète' if complete else 'incomplète, manque : ' + data.get('missing', '')}"]}


def route_after_synthesis(state):
    """Enchaînement : retourne à l'orchestrateur s'il manque une information."""
    if state.get("missing") and state["iteration"] < MAX_ITERATIONS:
        return "orchestrator"
    return "reflection" if state.get("draft") else "finalize"


def reflection(state):
    """Reflection : vérifie la réponse et la corrige si besoin."""
    user = (f"Question : {state['standalone_question']}\n\nRéponse proposée :\n{state['draft']}\n\n"
            f"Résultats des agents :\n{_results_text(state['results'])}")
    try:
        data, metric = call_llm("reflection", REFLECTION_PROMPT, user)
    except Exception as error:
        return {"answer": state["draft"], "trace": [f"Reflection : erreur ({error}), réponse gardée"]}
    verdict = data.get("verdict", "ok")
    update = {"metrics": [metric], "trace": [f"Reflection : verdict {verdict}"]}
    if verdict == "insufficient" and state["iteration"] < MAX_ITERATIONS:
        return {**update, "missing": data.get("missing") or state["question"], "draft": ""}
    answer = data.get("answer") if verdict == "corrected" and data.get("answer") else state["draft"]
    return {**update, "answer": answer, "missing": ""}


def route_after_reflection(state):
    return "orchestrator" if state.get("missing") else "finalize"


def finalize(state):
    """Garde-fou de sortie, liste des sources citées et mise à jour de la mémoire."""
    results = state.get("results", [])
    if state.get("answer"):
        answer = state["answer"]
    elif results and all(r["status"] == "error" for r in results):
        answer = ("Les sources sont momentanément indisponibles (erreur technique). "
                  "Merci de réessayer dans quelques instants.")
    else:
        details = [r["answer"] for r in results if r["status"] == "empty" and r["agent"] == "sql"]
        answer = " ".join([REFUSAL_NOT_FOUND] + details)
    answer = check_output(answer)
    cited = set(re.findall(r"\[([DSW]\d+)\]", answer))
    trace = []
    if not cited:  # filet de sécurité : sources réellement utilisées par les agents
        cited = {label for r in state.get("results", []) if r["status"] in ("ok", "insufficient")
                 for label in re.findall(r"\[([DSW]\d+)\]", r["answer"])}
        if cited:
            trace.append("Réponse finale : aucune étiquette dans le texte, sources des agents affichées")
    sources = [s for r in state.get("results", []) for s in r["sources"] if s["label"] in cited]
    return {"answer": answer, "sources": sources, "messages": [AIMessage(answer)],
            "trace": trace + [f"Réponse finale : {len(sources)} source(s) citée(s)"]}


def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("guard_input", guard_input)
    graph.add_node("orchestrator", orchestrator)
    for name in AGENTS:
        graph.add_node(f"{name}_agent", make_agent_node(name))
        graph.add_edge(f"{name}_agent", "synthesizer")
    graph.add_node("synthesizer", synthesizer)
    graph.add_node("reflection", reflection)
    graph.add_node("finalize", finalize)

    graph.add_edge(START, "guard_input")
    graph.add_conditional_edges("guard_input", lambda s: "finalize" if s.get("stop") else "orchestrator",
                                ["orchestrator", "finalize"])
    graph.add_conditional_edges("orchestrator", route_after_orchestrator,
                                [f"{n}_agent" for n in AGENTS] + ["synthesizer", "finalize"])
    graph.add_conditional_edges("synthesizer", route_after_synthesis,
                                ["orchestrator", "reflection", "finalize"])
    graph.add_conditional_edges("reflection", route_after_reflection, ["orchestrator", "finalize"])
    graph.add_edge("finalize", END)
    return graph.compile(checkpointer=MemorySaver())


GRAPH = build_graph()


def ask_agent(question, thread_id="cli", agents=None):
    """Pose une question ; le thread_id identifie la conversation (mémoire).
    agents limite les agents utilisables (ex. ["documents"] pour la comparaison)."""
    config = {"configurable": {"thread_id": thread_id}, "recursion_limit": RECURSION_LIMIT}
    return GRAPH.invoke({"messages": [HumanMessage(question)],
                         "allowed_agents": agents or list(AGENTS)}, config)


def print_result(state):
    print("--- TRACE ---")
    for step in state["trace"]:
        print(f"- {step}")
    print(f"\n--- RÉPONSE ---\n{state['answer']}\n\n--- SOURCES ---")
    for s in state["sources"]:
        where = s.get("url") or (f"page {s['page']}" if s.get("page") else s.get("sql", ""))
        print(f"[{s['label']}] {s['title']} | {where}")
    calls = state["metrics"]
    print(f"\n--- COÛT --- {len(calls)} appel(s) LLM | "
          f"{sum(m['input_tokens'] for m in calls)} tokens entrée | "
          f"{sum(m['output_tokens'] for m in calls)} tokens sortie")


if __name__ == "__main__":
    thread = str(uuid.uuid4())
    questions = sys.argv[1:] or ["Combien d'incidents de type rançongiciel la base contient-elle ?"]
    for q in questions:
        print(f"\n================ QUESTION : {q}")
        print_result(ask_agent(q, thread))
