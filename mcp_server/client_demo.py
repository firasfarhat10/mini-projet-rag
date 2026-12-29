"""Démonstration : un client MCP lance le serveur, liste ses outils et les appelle."""
import asyncio
import json
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER = StdioServerParameters(command=sys.executable, args=["-m", "mcp_server.server"])


async def main():
    async with stdio_client(SERVER) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("=== OUTILS EXPOSÉS PAR LE SERVEUR MCP ===")
            for tool in tools.tools:
                print(f"- {tool.name} : {tool.description.splitlines()[0]}")

            print("\n=== APPEL : query_database ===")
            sql = ("SELECT e.secteur, COUNT(*) AS nb, SUM(i.cout_euros) AS cout FROM incidents i "
                   "JOIN entreprises e ON e.id = i.entreprise_id GROUP BY e.secteur ORDER BY cout DESC LIMIT 3")
            result = await session.call_tool("query_database", {"sql": sql})
            print(json.loads(result.content[0].text))

            print("\n=== APPEL REFUSÉ (lecture seule) ===")
            result = await session.call_tool("query_database", {"sql": "DROP TABLE incidents"})
            print(json.loads(result.content[0].text))


if __name__ == "__main__":
    asyncio.run(main())
