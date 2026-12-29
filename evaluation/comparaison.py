"""Étude comparative : RAG classique (projet précédent) contre Agentic RAG.
Même LLM (openai/gpt-oss-120b), mêmes documents, mêmes questions.
Les résultats sont enregistrés au fur et à mesure : on peut relancer pour reprendre."""
import csv
import json
import os
import sys
import time
import uuid
from pathlib import Path

os.environ.setdefault("AGENT_MODEL", "openai/gpt-oss-120b")  # même modèle que le RAG classique

import src.generation as rag_generation  # noqa: E402
from agent.graph import ask_agent  # noqa: E402
from src.reranking import rerank_chunks  # noqa: E402
from src.retrieval import retrieve_top_k  # noqa: E402

OUT_DIR = Path(__file__).resolve().parent
RESULTS_JSON = OUT_DIR / "resultats_comparaison.json"
RESULTS_CSV = OUT_DIR / "resultats_comparaison.csv"
PAUSE = 20  # secondes entre deux questions (limite de tokens par minute de Groq)

# (id, jeu, question, réponse attendue). Jeu "docs" : sources identiques. Jeu "multi" : apport SQL/Web.
QUESTIONS = [
    ("D1", "docs", "Quel numéro appeler pour être conseillé en cas d'hameçonnage ?",
     "0 805 805 817, INFO ESCROQUERIES (fiche hameçonnage p.1)"),
    ("D2", "docs", "En quoi consiste la règle de sauvegarde « 3-2-1 » ?",
     "3 copies, 2 supports différents, dont 1 hors ligne (ANSSI p.7)"),
    ("D3", "docs", "Que faut-il faire en cas d'attaque par rançongiciel ?",
     "Couper Internet, déconnecter sans éteindre, ne pas payer, porter plainte, CNIL sous 72 h "
     "(fiche rançongiciels p.3, ANSSI p.27-28)"),
    ("D4", "docs", "Combien d'exemplaires de mes fichiers dois-je garder, et où, pour ne rien perdre ?",
     "Comme D2 : 3 copies, 2 supports, 1 hors ligne (ANSSI p.7)"),
    ("D5", "docs", "Quel est le montant moyen d'une rançon demandée à une PME ?",
     "Refus : absent des documents"),
    ("D6", "docs", "Quelle longueur minimale l'ANSSI recommande-t-elle pour un mot de passe ?",
     "9 caractères (services peu critiques), 15 (services critiques) (ANSSI p.13)"),
    ("D7", "docs", "Comment reconnaître un message d'hameçonnage, et que faire si j'ai donné mon mot de passe ?",
     "Vérifier l'adresse du lien et l'expéditeur ; changer le mot de passe partout, conserver les preuves, "
     "signaler (fiche hameçonnage p.1)"),
    ("D8", "docs", "Faut-il payer la rançon d'un rançongiciel, et auprès de qui signaler l'attaque ?",
     "Ne pas payer ; plainte (police, gendarmerie), CNIL sous 72 h, assureur (fiche rançongiciels p.3, ANSSI p.28)"),
    ("M1", "multi", "Quelle entreprise de la base a subi l'incident le plus coûteux, et de quel type ?",
     "BTP Moreau, rançongiciel, 120 000 € (SQL)"),
    ("M2", "multi", "Combien de jours d'arrêt au total les rançongiciels ont-ils causés dans la base, et que "
     "recommande l'ANSSI pour redémarrer rapidement ?",
     "63 jours (SQL) + sauvegardes intègres (ANSSI p.27)"),
    ("M3", "multi", "Les entreprises de la base qui ont payé une rançon avaient-elles une sauvegarde 3-2-1, "
     "et que disent les recommandations officielles sur le paiement ?",
     "Garage Auto Plus, Imprimerie Lambert, BTP Moreau : aucune n'avait de sauvegarde 3-2-1 (SQL) ; "
     "ne pas payer (documents)"),
    ("M4", "multi", "Quelles sont les actualités récentes sur les rançongiciels visant les PME en France ?",
     "Actualités récentes avec URL (Web)"),
    ("M5", "multi", "Quel secteur de la base a subi le plus d'hameçonnages, que conseillent les guides officiels "
     "face à l'hameçonnage, et y a-t-il des campagnes d'hameçonnage récentes en France ?",
     "commerce, 2 incidents (SQL) + conseils (documents) + actualité (Web)"),
]


class UsageRecorder:
    """Enveloppe le client Groq du RAG classique pour mesurer ses tokens, sans modifier son code."""
    calls = []

    def __init__(self, api_key):
        from groq import Groq
        self._client = Groq(api_key=api_key)
        self.chat = self

    @property
    def completions(self):
        return self

    def create(self, **kwargs):
        response = self._client.chat.completions.create(**kwargs)
        UsageRecorder.calls.append((response.usage.prompt_tokens, response.usage.completion_tokens))
        return response


def run_classic_rag(question):
    """Pipeline du projet précédent, inchangé : retrieval, reranking, génération."""
    UsageRecorder.calls = []
    rag_generation.Groq = UsageRecorder
    start = time.perf_counter()
    result = rag_generation.generate_answer(question, rerank_chunks(question, retrieve_top_k(question)))
    return {"answer": result["answer"],
            "sources": [f"{s['source']} p.{s['page']}" for s in result["sources"]],
            "llm_calls": len(UsageRecorder.calls),
            "input_tokens": sum(c[0] for c in UsageRecorder.calls),
            "output_tokens": sum(c[1] for c in UsageRecorder.calls),
            "seconds": round(time.perf_counter() - start, 1)}


def run_agentic_rag(question, question_set):
    """Agentic RAG : documents seuls pour le jeu « docs », les 3 sources pour le jeu « multi »."""
    agents = ["documents"] if question_set == "docs" else None
    start = time.perf_counter()
    state = ask_agent(question, f"eval-{uuid.uuid4().hex[:8]}", agents)
    sources = []
    for s in state["sources"]:
        where = s.get("url") or (f"p.{s['page']}" if s.get("page") else "SQL")
        sources.append(f"[{s['label']}] {s['title']} {where}")
    return {"answer": state["answer"], "sources": sources,
            "agents": sorted({r["agent"] for r in state.get("results", [])}),
            "llm_calls": len(state["metrics"]),
            "input_tokens": sum(m["input_tokens"] for m in state["metrics"]),
            "output_tokens": sum(m["output_tokens"] for m in state["metrics"]),
            "seconds": round(time.perf_counter() - start, 1)}


def export_csv(results):
    """Un tableau à compléter à la main : exactitude et hallucination de chaque réponse."""
    with RESULTS_CSV.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file, delimiter=";")
        writer.writerow(["id", "jeu", "systeme", "question", "attendu", "reponse", "sources",
                         "appels_llm", "tokens_entree", "tokens_sortie", "secondes",
                         "exactitude (2=juste, 1=partiel, 0=faux)", "hallucination (oui/non)"])
        for qid, qset, question, expected in QUESTIONS:
            for system in ("rag_classique", "agentic_rag"):
                r = results.get(f"{qid}|{system}")
                if r:
                    writer.writerow([qid, qset, system, question, expected, r["answer"], " ; ".join(r["sources"]),
                                     r["llm_calls"], r["input_tokens"], r["output_tokens"], r["seconds"], "", ""])


if __name__ == "__main__":
    only = sys.argv[1] if len(sys.argv) > 1 else None  # ex. "docs" ou "multi" pour un seul jeu
    results = json.loads(RESULTS_JSON.read_text(encoding="utf-8")) if RESULTS_JSON.exists() else {}
    stopped = False
    print("Préchauffage : chargement des modèles d'embedding et de reranking (non chronométré)")
    rerank_chunks("test", retrieve_top_k("test"))
    for qid, qset, question, _ in QUESTIONS:
        if (only and qset != only) or stopped:
            continue
        for system, run in (("rag_classique", lambda: run_classic_rag(question)),
                            ("agentic_rag", lambda: run_agentic_rag(question, qset))):
            key = f"{qid}|{system}"
            if key in results:
                continue
            print(f">>> {qid} {system} : {question}")
            try:
                results[key] = run()
            except Exception as error:  # quota épuisé, réseau... : on garde ce qui est fait
                print(f"ARRÊT : {error}\nRelancez plus tard (ou avec l'autre clé Groq) pour reprendre ici.")
                stopped = True
                break
            r = results[key]
            print(f"    {r['llm_calls']} appel(s), {r['input_tokens']}+{r['output_tokens']} tokens, "
                  f"{r['seconds']} s | {r['answer'][:120]}")
            RESULTS_JSON.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
            time.sleep(PAUSE)
    export_csv(results)
    print(f"\n{len(results)}/{2 * len(QUESTIONS)} exécutions faites. Tableau : {RESULTS_CSV.name}")
