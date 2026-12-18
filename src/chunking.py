"""Étape 3 - Chunking & Metadata : découper le texte en gardant source et page."""
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.loading import load_documents
from src.preprocessing import extract_and_clean_text

CHUNK_SIZE = 800      # taille maximale d'un chunk, en caractères
CHUNK_OVERLAP = 120   # texte répété entre deux chunks voisins, en caractères


def create_chunks(pages, chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP):
    """Découpe chaque page et retourne une liste de chunks avec métadonnées."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n", ". ", " ", ""],
        keep_separator="end",
    )
    chunks = []
    for page in pages:
        for number, text in enumerate(splitter.split_text(page["text"])):
            chunks.append({
                "chunk_id": f"{Path(page['source']).stem}_p{page['page']}_c{number}",
                "source": page["source"],
                "page": page["page"],
                "text": text,
            })
    return chunks


if __name__ == "__main__":
    chunks = create_chunks(extract_and_clean_text(load_documents()))
    print("=== ETAPE 3 : CHUNKING ET METADONNEES ===")
    print(f"chunk_size = {CHUNK_SIZE} | chunk_overlap = {CHUNK_OVERLAP} | unité = caractères")
    print(f"Nombre total de chunks : {len(chunks)}")
    examples = [
        next(c for c in chunks if c["source"] == "anssi_tpe_pme.pdf" and c["page"] == 11),
        next(c for c in chunks if c["source"] == "fiche_rancongiciels.pdf" and c["page"] == 3),
    ]
    for chunk in examples:
        print(f"\n--- {chunk['chunk_id']} ---")
        print(f"source : {chunk['source']} | page : {chunk['page']} | "
              f"longueur : {len(chunk['text'])} caractères")
        print(chunk["text"])