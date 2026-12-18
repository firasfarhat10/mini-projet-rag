"""Étape 5 - Indexing & Storage : ranger les vecteurs dans FAISS."""
import json
from pathlib import Path

import faiss

from src.chunking import create_chunks
from src.embeddings import EMBEDDING_MODEL, embed_passages
from src.loading import load_documents
from src.preprocessing import extract_and_clean_text

STORE_DIR = Path(__file__).resolve().parent.parent / "vector_store"
INDEX_FILE = STORE_DIR / "index.faiss"
CHUNKS_FILE = STORE_DIR / "chunks.json"


def build_index():
    """Lance les étapes 1 à 4, crée l'index FAISS et l'enregistre sur le disque."""
    chunks = create_chunks(extract_and_clean_text(load_documents()))
    vectors = embed_passages([chunk["text"] for chunk in chunks])
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)

    STORE_DIR.mkdir(exist_ok=True)
    faiss.write_index(index, str(INDEX_FILE))
    CHUNKS_FILE.write_text(json.dumps(chunks, ensure_ascii=False, indent=2), encoding="utf-8")
    return index, chunks


def load_index():
    """Recharge l'index enregistré, ou le construit s'il n'existe pas encore."""
    if not (INDEX_FILE.exists() and CHUNKS_FILE.exists()):
        return build_index()
    index = faiss.read_index(str(INDEX_FILE))
    chunks = json.loads(CHUNKS_FILE.read_text(encoding="utf-8"))
    return index, chunks


if __name__ == "__main__":
    build_index()
    index, chunks = load_index()
    print("=== ETAPE 5 : INDEXATION FAISS ===")
    print(f"Modèle d'embedding : {EMBEDDING_MODEL}")
    print(f"Type d'index : {type(index).__name__} (recherche exacte)")
    print(f"Nombre de vecteurs indexés : {index.ntotal}")
    print(f"Dimension des vecteurs : {index.d}")
    print(f"Nombre de chunks enregistrés : {len(chunks)}")
    print(f"Fichiers : {INDEX_FILE.name}, {CHUNKS_FILE.name} (dossier {STORE_DIR.name})")