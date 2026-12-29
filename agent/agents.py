"""Les 3 agents spécialisés : documents, SQL et Web."""
import json
from datetime import date

from agent.config import MAX_ATTEMPTS, call_llm
from agent.tools import get_database_schema, query_database, search_documents, web_search

EVIDENCE_PROMPT = """Tu es l'agent {name} d'un assistant de cybersécurité pour TPE/PME.
Réponds à la tâche UNIQUEMENT avec les éléments fournis, en français, en citant chaque
information avec l'étiquette de l'élément qui la contient, par exemple [{prefix}1].
N'ajoute aucune information absente des éléments, même si elle te semble vraie ou utile.
Si les éléments ne suffisent pas, mets "sufficient" à false et propose une meilleure
requête de recherche (mots-clés) dans "better_query".
Réponds uniquement en JSON : {{"answer": "...", "sufficient": true, "better_query": ""}}"""

SQL_PROMPT = """Tu es l'agent SQL d'un assistant de cybersécurité pour TPE/PME.
Écris UNE requête SQLite en lecture seule (SELECT) qui répond à la tâche.
Utilise des jointures, filtres et agrégations si besoin. Les données sont fictives.
Valeurs exactes de type_incident : 'hameçonnage', 'rançongiciel', 'vol de mot de passe',
'fuite de données', 'arnaque au président'. Gravité : 'faible', 'moyenne', 'élevée'.
Mesures : 'sauvegarde 3-2-1', 'double authentification', 'antivirus',
'mises à jour automatiques', 'sensibilisation des employés', 'gestionnaire de mots de passe'.
rancon_payee vaut 0 ou 1. Les dates sont au format 'AAAA-MM-JJ'.
Sélectionne toujours des colonnes lisibles (par exemple e.nom de l'entreprise) plutôt que
de simples identifiants.
IMPORTANT : si la tâche demande une donnée qui n'existe pas dans le schéma (par exemple un
chiffre d'affaires), n'invente pas d'équivalent et ne renomme jamais une colonne pour la
faire passer pour une autre. Réponds alors {{"sql": "", "missing": "donnée absente : ..."}}.
Schéma :
{schema}
Réponds uniquement en JSON : {{"sql": "SELECT ..."}}"""


def _result(agent, task, status, answer, sources, steps, metrics):
    return {"agent": agent, "task": task, "status": status, "answer": answer,
            "sources": sources, "steps": steps, "metrics": metrics}


def _evidence_agent(agent, prefix, task, offset, search, describe, note=""):
    """Boucle commune aux agents documents et Web : chercher, répondre, reformuler."""
    query, steps, metrics = task, [], []
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            items = search(query)
        except Exception as error:  # panne de l'outil : on le signale sans planter
            steps.append(f"Tentative {attempt} : erreur de l'outil ({error})")
            return _result(agent, task, "error", f"Outil indisponible : {error}", [], steps, metrics)
        steps.append(f"Tentative {attempt} : recherche « {query} » -> {len(items)} résultat(s)")
        if not items:
            query = f"{task} PME cybersécurité" if attempt == 1 else query
            continue
        sources = [{"label": f"{prefix}{offset + i}", **describe(item)}
                   for i, item in enumerate(items, start=1)]
        context = "\n\n".join(f"[{s['label']}] {s['content']}" for s in sources)
        try:
            data, metric = call_llm(f"agent_{agent}", EVIDENCE_PROMPT.format(name=agent, prefix=prefix),
                                    f"Tâche : {task}{note}\n\nÉléments :\n{context}")
        except Exception as error:  # LLM en erreur : l'agent échoue proprement
            steps.append(f"Tentative {attempt} : erreur du LLM ({str(error)[:150]})")
            return _result(agent, task, "error", f"Erreur du LLM : {error}", [], steps, metrics)
        metrics.append(metric)
        if data.get("sufficient", True) or attempt == MAX_ATTEMPTS:
            status = "ok" if data.get("sufficient", True) else "insufficient"
            return _result(agent, task, status, data.get("answer", ""), sources, steps, metrics)
        query = data.get("better_query") or task
        steps.append(f"Résultat insuffisant : reformulation en « {query} »")
    return _result(agent, task, "empty", "Aucun résultat trouvé.", [], steps, metrics)


def documents_agent(task, offset=0):
    """Agent Documents : interroge les guides PDF via le retriever du projet RAG."""
    return _evidence_agent(
        "documents", "D", task, offset,
        lambda q: search_documents.invoke({"query": q}),
        lambda c: {"type": "document", "title": c["source"], "page": c["page"],
                   "content": f"({c['source']}, p.{c['page']}) {c['text']}"},
    )


def web_agent(task, offset=0):
    """Agent Web : recherche DuckDuckGo et réponse avec les URL consultées."""
    return _evidence_agent(
        "web", "W", task, offset,
        lambda q: web_search.invoke({"query": q, "max_results": 5}),
        lambda r: {"type": "web", "title": r["title"], "url": r["url"],
                   "content": f"{r['title']} ({r['url']}) : {r['snippet']}"},
        note=f" (nous sommes le {date.today():%d/%m/%Y} ; signale si une information semble datée)",
    )


def sql_agent(task, offset=0):
    """Agent SQL : traduit la tâche en SQL, l'exécute et corrige en cas d'erreur."""
    steps, metrics, error = [], [], ""
    system = SQL_PROMPT.format(schema=get_database_schema.invoke({}))
    for attempt in range(1, MAX_ATTEMPTS + 1):
        user = f"Tâche : {task}"
        if error:
            user += f"\n\nTa requête précédente a échoué : {error}\nCorrige-la."
        try:
            data, metric = call_llm("agent_sql", system, user)
            metrics.append(metric)
            sql = data.get("sql", "")
            if not sql:  # donnée absente de la base : on le dit au lieu d'inventer
                reason = data.get("missing") or "donnée absente de la base"
                steps.append(f"Tentative {attempt} : pas de requête possible ({reason})")
                return _result("sql", task, "empty", f"La base ne contient pas cette information "
                               f"({reason}).", [], steps, metrics)
            rows = query_database.invoke({"sql": sql})
        except Exception as exc:
            error = str(exc)
            steps.append(f"Tentative {attempt} : échec ({error})")
            continue
        steps.append(f"Tentative {attempt} : {sql} -> {len(rows['rows'])} ligne(s)")
        label = f"S{offset + 1}"
        table = json.dumps({"colonnes": rows["columns"], "lignes": rows["rows"]}, ensure_ascii=False)
        source = {"label": label, "type": "sql", "title": "Base cyber_pme.db (données fictives)",
                  "sql": sql, "content": table}
        status = "ok" if rows["rows"] else "empty"
        answer = f"[{label}] Résultat de la requête : {table}" if rows["rows"] else "Aucune ligne trouvée."
        return _result("sql", task, status, answer, [source], steps, metrics)
    return _result("sql", task, "error", f"Requête SQL impossible : {error}", [], steps, metrics)


AGENTS = {"documents": documents_agent, "sql": sql_agent, "web": web_agent}
