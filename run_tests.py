"""Lance les 5 tests de la fiche-réponse et enregistre les résultats."""
import time
from pathlib import Path

from src.generation import generate_answer
from src.reranking import rerank_chunks
from src.retrieval import retrieve_top_k

RESULTS_FILE = Path(__file__).resolve().parent / "resultats_tests.md"

TESTS = [
    ("T1 - explicite", "Quel numéro appeler pour être conseillé en cas d'hameçonnage ?",
     "INFO ESCROQUERIES, 0 805 805 817, numéro gratuit (fiche_hameconnage.pdf, p.1)"),
    ("T2 - explicite", "En quoi consiste la règle de sauvegarde « 3-2-1 » ?",
     "3 copies, sur 2 supports différents, dont 1 hors ligne (anssi_tpe_pme.pdf, p.7)"),
    ("T3 - multi-passages", "Que faut-il faire en cas d'attaque par rançongiciel ?",
     "Couper Internet, déconnecter les machines sans les éteindre, ne pas payer, porter plainte, "
     "notifier la CNIL sous 72 h si des données personnelles sont touchées "
     "(fiche_rancongiciels.pdf, p.3 ; anssi_tpe_pme.pdf, p.27 et 28)"),
    ("T4 - reformulation de T2", "Combien d'exemplaires de mes fichiers dois-je garder, et où, "
     "pour ne rien perdre ?",
     "Même réponse que T2 (anssi_tpe_pme.pdf, p.7)"),
    ("T5 - absente", "Quel est le montant moyen d'une rançon demandée à une PME ?",
     "Refus : l'information n'est pas dans le corpus"),
]


def run_test(name, question, expected):
    """Exécute une question et retourne le résultat au format Markdown."""
    selected = rerank_chunks(question, retrieve_top_k(question))
    result = generate_answer(question, selected)
    sources = [f"[{s['number']}] {s['source']}, page {s['page']}" for s in result["sources"]]
    chunks = [f"{c['rerank_rank']}. {c['chunk_id']} (était n°{c['vector_rank']})" for c in selected]
    return "\n\n".join([
        f"## {name}",
        f"**Question :** {question}",
        f"**Réponse attendue :** {expected}",
        f"**Réponse générée :**\n\n{result['answer']}",
        f"**Sources citées :** {' ; '.join(sources) or 'aucune'}",
        "**Chunks envoyés au LLM :**\n\n" + "\n".join(chunks),
    ])


if __name__ == "__main__":
    reports = []
    for position, test in enumerate(TESTS):
        if position:
            time.sleep(20)  # respecte la limite gratuite de Groq
        report = run_test(*test)
        print(report, "\n")
        reports.append(report)
    RESULTS_FILE.write_text("# Résultats des 5 tests\n\n" + "\n\n".join(reports) + "\n", encoding="utf-8")
    print(f"Résultats enregistrés dans {RESULTS_FILE.name}")
