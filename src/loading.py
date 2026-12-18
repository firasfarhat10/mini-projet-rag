"""Étape 1 - Loading : charger les documents PDF du corpus."""
from pathlib import Path

import fitz  # PyMuPDF

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def load_documents(data_dir=DATA_DIR):
    """Ouvre chaque PDF du dossier et retourne la liste des documents."""
    documents = []
    for path in sorted(Path(data_dir).glob("*.pdf")):
        with fitz.open(path) as pdf:
            documents.append({
                "source": path.name,
                "path": str(path),
                "n_pages": len(pdf),
                "n_chars": sum(len(page.get_text()) for page in pdf),
                "format": f"{pdf[0].rect.width:.0f} x {pdf[0].rect.height:.0f}",
            })
    if not documents:
        raise FileNotFoundError(f"Aucun PDF trouvé dans {data_dir}")
    return documents


if __name__ == "__main__":
    docs = load_documents()
    print("=== ETAPE 1 : DOCUMENTS CHARGES ===")
    for doc in docs:
        print(f"- {doc['source']} | {doc['n_pages']} pages | "
              f"{doc['n_chars']} caractères | format {doc['format']}")
    print(f"TOTAL : {len(docs)} documents, {sum(d['n_pages'] for d in docs)} pages")