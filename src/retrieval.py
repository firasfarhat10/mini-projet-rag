"""Étape 6 - Retrieval : retrouver les chunks les plus proches de la question."""
from src.embeddings import embed_query
from src.indexing import load_index

TOP_K = 10  # nombre de chunks récupérés par la recherche vectorielle


def retrieve_top_k(question, k=TOP_K):
    """Vectorise la question et retourne les k chunks les plus similaires."""
    index, chunks = load_index()
    scores, positions = index.search(embed_query(question), min(k, index.ntotal))
    return [
        {**chunks[position], "vector_rank": rank, "vector_score": float(score)}
        for rank, (position, score) in enumerate(zip(positions[0], scores[0]), start=1)
    ]


if __name__ == "__main__":
    question = "Que faut-il faire en cas d'attaque par rançongiciel ?"
    results = retrieve_top_k(question)
    print("=== ETAPE 6 : RETRIEVAL (recherche vectorielle) ===")
    print(f"Question : {question}")
    print(f"Top-k = {len(results)}\n")
    for chunk in results:
        extract = chunk["text"].replace("\n", " ")[:80]
        print(f"{chunk['vector_rank']:>2}. score {chunk['vector_score']:.3f} | "
              f"{chunk['source']} p.{chunk['page']} | {extract}...")