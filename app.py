"""Interface Streamlit de l'assistant documentaire."""
import streamlit as st

from src.generation import generate_answer
from src.reranking import rerank_chunks
from src.retrieval import retrieve_top_k


def ask(question):
    """Enchaîne recherche, reranking et génération pour une question."""
    candidates = retrieve_top_k(question)
    selected = rerank_chunks(question, candidates)
    result = generate_answer(question, selected)
    return {"question": question, "candidates": candidates, "selected": selected, **result}


def show_sources(sources):
    """Affiche les documents et les pages cités dans la réponse."""
    if sources:
        st.markdown("**Sources :**")
        for source in sources:
            st.markdown(f"- [{source['number']}] `{source['source']}`, page {source['page']}")
    else:
        st.info("Aucune source citée.")


def show_diagnostic(entry):
    """Affiche les chunks avant et après le reranking."""
    new_ranks = {chunk["chunk_id"]: chunk["rerank_rank"] for chunk in entry["selected"]}
    with st.expander("🔍 Diagnostic : recherche et reranking", expanded=True):
        st.markdown(f"**Avant : Top-{len(entry['candidates'])} de la recherche vectorielle**")
        st.dataframe([{
            "Rang avant": chunk["vector_rank"],
            "Rang après": str(new_ranks.get(chunk["chunk_id"], "écarté")),
            "Score vectoriel": round(chunk["vector_score"], 3),
            "Document": chunk["source"],
            "Page": chunk["page"],
            "Chunk": chunk["chunk_id"],
        } for chunk in entry["candidates"]], hide_index=True)

        st.markdown(f"**Après : Top-{len(entry['selected'])} envoyés au LLM**")
        for chunk in entry["selected"]:
            st.markdown(f"**[{chunk['rerank_rank']}]** `{chunk['source']}`, page {chunk['page']} "
                        f"(était n°{chunk['vector_rank']}, score {chunk['rerank_score']:.3f})")
            st.text(chunk["text"])


def show_entry(entry, diagnostic):
    """Affiche un échange : question, réponse, sources et diagnostic."""
    with st.chat_message("user"):
        st.markdown(entry["question"])
    with st.chat_message("assistant"):
        st.markdown(entry["answer"])
        show_sources(entry["sources"])
        if diagnostic:
            show_diagnostic(entry)


def main():
    """Construit la page et gère l'historique de la session."""
    st.set_page_config(page_title="Assistant cybersécurité TPE/PME", page_icon="🛡️")
    st.title("🛡️ Assistant cybersécurité TPE/PME")
    st.caption("Réponses fondées uniquement sur les documents de l'ANSSI et de Cybermalveillance.gouv.fr")

    if "history" not in st.session_state:
        st.session_state.history = []

    with st.sidebar:
        diagnostic = st.toggle("Mode diagnostic")
        if st.button("Effacer l'historique"):
            st.session_state.history = []

    question = st.chat_input("Posez votre question")
    if question:
        try:
            with st.spinner("Recherche dans les documents..."):
                st.session_state.history.append(ask(question))
        except Exception as error:
            st.error(f"Impossible de répondre : {error}")

    for entry in st.session_state.history:
        show_entry(entry, diagnostic)


if __name__ == "__main__":
    main()