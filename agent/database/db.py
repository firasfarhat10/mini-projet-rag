"""Base SQLite : création, alimentation et requêtes en lecture seule."""
import re
import sqlite3
from pathlib import Path

DB_DIR = Path(__file__).resolve().parent
DB_FILE = DB_DIR / "cyber_pme.db"
MAX_ROWS = 50
FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|alter|create|replace|attach|detach|pragma|vacuum|reindex)\b",
    re.IGNORECASE,
)


def create_database():
    """Recrée la base à partir de schema.sql (tables) et seed.sql (données)."""
    with sqlite3.connect(DB_FILE) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript((DB_DIR / "schema.sql").read_text(encoding="utf-8"))
        conn.executescript((DB_DIR / "seed.sql").read_text(encoding="utf-8"))


def get_schema():
    """Retourne le schéma des tables, à donner au LLM pour écrire du SQL."""
    with sqlite3.connect(f"file:{DB_FILE}?mode=ro", uri=True) as conn:
        rows = conn.execute("SELECT sql FROM sqlite_master WHERE type = 'table'").fetchall()
    return "\n\n".join(row[0] for row in rows)


def check_read_only(sql):
    """Refuse toute requête qui n'est pas une seule lecture (SELECT)."""
    query = sql.strip().rstrip(";").strip()
    if ";" in query:
        raise ValueError("Une seule requête à la fois est autorisée.")
    if not re.match(r"^(select|with)\b", query, re.IGNORECASE):
        raise ValueError("Seules les requêtes SELECT sont autorisées.")
    if FORBIDDEN.search(query):
        raise ValueError("Requête refusée : mot-clé d'écriture détecté.")
    return query


def run_read_only_query(sql, max_rows=MAX_ROWS):
    """Exécute une requête SELECT sur une connexion ouverte en lecture seule."""
    query = check_read_only(sql)
    with sqlite3.connect(f"file:{DB_FILE}?mode=ro", uri=True) as conn:
        conn.execute("PRAGMA query_only = ON")
        cursor = conn.execute(query)
        columns = [col[0] for col in cursor.description]
        rows = cursor.fetchmany(max_rows)
    return {"columns": columns, "rows": rows}


if __name__ == "__main__":
    create_database()
    print("=== BASE SQL : cyber_pme.db (données fictives) ===")
    for table in ("entreprises", "incidents", "mesures"):
        count = run_read_only_query(f"SELECT COUNT(*) FROM {table}")["rows"][0][0]
        print(f"- {table} : {count} lignes")

    print("\nExemple (jointure + filtre + agrégation) : coût des rançongiciels par secteur")
    result = run_read_only_query("""
        SELECT e.secteur, COUNT(*) AS nb, SUM(i.cout_euros) AS cout_total
        FROM incidents i JOIN entreprises e ON e.id = i.entreprise_id
        WHERE i.type_incident = 'rançongiciel'
        GROUP BY e.secteur ORDER BY cout_total DESC
    """)
    print(" | ".join(result["columns"]))
    for row in result["rows"]:
        print(" | ".join(str(value) for value in row))

    print("\nTest lecture seule :")
    try:
        run_read_only_query("DELETE FROM incidents")
    except ValueError as error:
        print(f"Refusé comme prévu -> {error}")
