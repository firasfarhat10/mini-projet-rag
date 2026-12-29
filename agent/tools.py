"""Les 3 outils de l'agent : documents, base SQL et recherche Web."""
from ddgs import DDGS
from ddgs.exceptions import DDGSException
from langchain_core.tools import tool

from agent.database.db import get_schema, run_read_only_query
from src.reranking import rerank_chunks
from src.retrieval import retrieve_top_k


@tool
def search_documents(query: str) -> list[dict]:
    """Cherche dans les guides officiels (ANSSI, Cybermalveillance.gouv.fr).
    Réutilise le retriever et le reranking du projet RAG précédent."""
    chunks = rerank_chunks(query, retrieve_top_k(query))
    return [
        {"source": chunk["source"], "page": chunk["page"], "text": chunk["text"],
         "score": round(chunk["rerank_score"], 3)}
        for chunk in chunks
    ]


@tool
def query_database(sql: str) -> dict:
    """Exécute une requête SELECT sur la base SQLite des PME (lecture seule)."""
    return run_read_only_query(sql)


@tool
def get_database_schema() -> str:
    """Retourne le schéma des tables (entreprises, incidents, mesures)."""
    return get_schema()


@tool
def web_search(query: str, max_results: int = 5) -> list[dict]:
    """Cherche des informations récentes sur le Web avec DuckDuckGo.
    Retourne une liste vide si aucun résultat n'est trouvé."""
    try:
        results = DDGS().text(query, region="fr-fr", max_results=max_results)
    except DDGSException as error:
        if "No results found" in str(error):
            return []  # recherche infructueuse : l'agent pourra reformuler
        raise  # vraie erreur (réseau, blocage) : l'agent la traitera
    return [{"title": r["title"], "url": r["href"], "snippet": r["body"]} for r in results]


if __name__ == "__main__":
    print("=== OUTIL 1 : search_documents ===")
    for doc in search_documents.invoke({"query": "règle de sauvegarde 3-2-1"})[:2]:
        print(f"- {doc['source']} p.{doc['page']} (score {doc['score']}) : {doc['text'][:90]}...")

    print("\n=== OUTIL 2 : query_database ===")
    result = query_database.invoke({"sql": (
        "SELECT e.nom, i.type_incident, i.cout_euros FROM incidents i "
        "JOIN entreprises e ON e.id = i.entreprise_id ORDER BY i.cout_euros DESC LIMIT 3")})
    print(result["columns"])
    for row in result["rows"]:
        print(row)

    print("\n=== OUTIL 3 : web_search ===")
    for page in web_search.invoke({"query": "cybermalveillance rançongiciel PME", "max_results": 3}):
        print(f"- {page['title']} | {page['url']}")
    print(f"Recherche sans résultat -> {web_search.invoke({'query': 'zxqvbnmpoiuy kjhgfdsa'})}")