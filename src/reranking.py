"""Opération avancée - Reranking : reclasser les chunks avec un Cross-Encoder."""
from functools import lru_cache

from sentence_transformers import CrossEncoder

from src.retrieval import retrieve_top_k

RERANKER_MODEL = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"
TOP_N = 6  # nombre de chunks gardés après le reranking


@lru_cache(maxsize=1)
def get_reranker():
    """Charge le Cross-Encoder une seule fois, puis le réutilise."""
    return CrossEncoder(RERANKER_MODEL)


def rerank_chunks(question, candidates, top_n=TOP_N):
    """Note chaque paire (question, chunk) et garde les top_n meilleurs chunks."""
    if not candidates:
        return []
    scores = get_reranker().predict([(question, chunk["text"]) for chunk in candidates])
    scored = [{**chunk, "rerank_score": float(score)}
              for chunk, score in zip(candidates, scores)]
    scored.sort(key=lambda chunk: chunk["rerank_score"], reverse=True)
    return [{**chunk, "rerank_rank": rank} for rank, chunk in enumerate(scored[:top_n], start=1)]


if __name__ == "__main__":
    question = "Que faut-il faire en cas d'attaque par rançongiciel ?"
    candidates = retrieve_top_k(question)
    selected = rerank_chunks(question, candidates)

    print("=== RETRIEVAL + RERANKING ===")
    print(f"Question : {question}")
    print(f"\n--- AVANT : Top-{len(candidates)} de la recherche vectorielle ---")
    for chunk in candidates:
        print(f"{chunk['vector_rank']:>2}. score {chunk['vector_score']:.3f} | "
              f"{chunk['source']} p.{chunk['page']} | {chunk['chunk_id']}")

    print(f"\n--- APRES : Top-{len(selected)} gardés par le Cross-Encoder ---")
    for chunk in selected:
        extract = chunk["text"].replace("\n", " ")[:150]
        print(f"{chunk['rerank_rank']}. (était n°{chunk['vector_rank']}) "
              f"score {chunk['rerank_score']:.3f} | {chunk['source']} p.{chunk['page']}")
        print(f"   {extract}...")