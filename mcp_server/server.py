"""Bonus MCP : expose la base SQL des PME et la recherche documentaire via un serveur MCP.
N'importe quel client MCP (Claude Desktop, MCP Inspector, un agent LangChain...) peut les utiliser."""
from mcp.server.mcpserver import MCPServer

from agent.database.db import get_schema, run_read_only_query

mcp = MCPServer("cyber-pme")


@mcp.tool()
def database_schema() -> str:
    """Retourne le schéma des tables entreprises, incidents et mesures (données fictives)."""
    return get_schema()


@mcp.tool()
def query_database(sql: str) -> dict:
    """Exécute une requête SELECT en lecture seule sur la base des PME (50 lignes maximum).
    Toute requête d'écriture (INSERT, UPDATE, DELETE, DROP...) est refusée."""
    try:
        return run_read_only_query(sql)
    except Exception as error:
        return {"error": str(error)}


@mcp.tool()
def search_documents(query: str) -> list[dict]:
    """Cherche dans les guides ANSSI et Cybermalveillance.gouv.fr (retriever + reranking du RAG)."""
    from agent.tools import search_documents as tool  # import tardif : modèles chargés à la demande
    return tool.invoke({"query": query})


if __name__ == "__main__":
    mcp.run()  # transport stdio : le client lance ce script et dialogue par l'entrée/sortie standard
