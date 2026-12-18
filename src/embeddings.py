"""Étape 4 - Embeddings : transformer les textes en vecteurs."""
from functools import lru_cache

from sentence_transformers import SentenceTransformer

from src.chunking import create_chunks
from src.loading import load_documents
from src.preprocessing import extract_and_clean_text

EMBEDDING_MODEL = "intfloat/multilingual-e5-small"


@lru_cache(maxsize=1)
def get_embedding_model():
    """Charge le modèle une seule fois, puis le réutilise."""
    return SentenceTransformer(EMBEDDING_MODEL)


def embed_passages(texts):
    """Vectorise les chunks. Le modèle E5 exige le préfixe 'passage: '."""
    return get_embedding_model().encode(
        [f"passage: {text}" for text in texts],
        normalize_embeddings=True,
        convert_to_numpy=True,
    ).astype("float32")


def embed_query(question):
    """Vectorise la question. Le modèle E5 exige le préfixe 'query: '."""
    return get_embedding_model().encode(
        [f"query: {question}"],
        normalize_embeddings=True,
        convert_to_numpy=True,
    ).astype("float32")


if __name__ == "__main__":
    chunks = create_chunks(extract_and_clean_text(load_documents()))
    vectors = embed_passages([chunk["text"] for chunk in chunks])
    print("=== ETAPE 4 : EMBEDDINGS ===")
    print(f"Modèle : {EMBEDDING_MODEL}")
    print(f"Nombre de vecteurs : {vectors.shape[0]} | dimension : {vectors.shape[1]}")
    print(f"Début du premier vecteur : {vectors[0][:5]}")