"""Étape 8 - Answer Generation : générer la réponse avec un LLM et citer les sources."""
import os
import re
import sys

from dotenv import load_dotenv
from groq import Groq

from src.augmentation import REFUSAL, build_prompt
from src.reranking import rerank_chunks
from src.retrieval import retrieve_top_k

LLM_MODEL = "openai/gpt-oss-120b"


def extract_sources(answer, chunks):
    """Retourne les documents et pages réellement cités dans la réponse."""
    sources = []
    for number in sorted({int(n) for n in re.findall(r"\[(\d+)\]", answer)}):
        if 1 <= number <= len(chunks):
            chunk = chunks[number - 1]
            sources.append({"number": number, "source": chunk["source"], "page": chunk["page"]})
    return sources


def generate_answer(question, chunks):
    """Envoie le prompt au LLM et retourne la réponse avec ses sources."""
    load_dotenv()
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY est absente : vérifiez votre fichier .env")

    response = Groq(api_key=api_key).chat.completions.create(
        model=LLM_MODEL,
        messages=build_prompt(question, chunks),
        temperature=0,
        max_completion_tokens=2000,
        reasoning_effort="low",
    )
    answer = (response.choices[0].message.content or "").strip()
    answer = re.sub(r"【(\d+)[^】]*】", r"[\1]", answer)  # uniformise le format des citations
    if not answer or REFUSAL in answer:
        return {"answer": REFUSAL, "sources": []}
    return {"answer": answer, "sources": extract_sources(answer, chunks)}


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "Que faut-il faire en cas d'attaque par rançongiciel ?"
    selected = rerank_chunks(question, retrieve_top_k(question))
    result = generate_answer(question, selected)

    print("=== ETAPES 7 ET 8 : REPONSE FINALE ===")
    print(f"Modèle : {LLM_MODEL}")
    print(f"Question : {question}\n")
    print(f"Réponse :\n{result['answer']}\n")
    print("Sources utilisées :")
    for source in result["sources"]:
        print(f"[{source['number']}] {source['source']}, page {source['page']}")
    if not result["sources"]:
        print("Aucune")