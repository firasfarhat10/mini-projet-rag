"""Interface Streamlit de l'assistant Agentic RAG multi-sources."""
import uuid

import streamlit as st

from agent.config import LLM_MODEL
from agent.graph import ask_agent

ICONS = {"document": "📄", "sql": "🗄️", "web": "🌐"}


def show_sources(sources):
    """Affiche chaque source citée selon son type : document, base SQL ou page Web."""
    if not sources:
        st.info("Aucune source citée.")
        return
    st.markdown("**Sources :**")
    for s in sources:
        icon = ICONS[s["type"]]
        if s["type"] == "document":
            st.markdown(f"{icon} **[{s['label']}]** `{s['title']}`, page {s['page']}")
        elif s["type"] == "web":
            st.markdown(f"{icon} **[{s['label']}]** [{s['title']}]({s['url']})")
        else:
            st.markdown(f"{icon} **[{s['label']}]** {s['title']}")
            st.code(s["sql"], language="sql")


def show_trace(state):
    """Traçabilité : actions, observations, coût en tokens et durée."""
    calls = state.get("metrics", [])
    with st.expander(f"🔍 Traçabilité : {len(state['trace'])} étapes, {len(calls)} appel(s) LLM"):
        for step in state["trace"]:
            st.markdown(f"- {step}")
        if calls:
            st.dataframe([{"Étape": m["node"], "Tokens entrée": m["input_tokens"],
                           "Tokens sortie": m["output_tokens"], "Durée (s)": m["seconds"]}
                          for m in calls], hide_index=True)
            st.caption(f"Total : {sum(m['input_tokens'] for m in calls)} tokens en entrée, "
                       f"{sum(m['output_tokens'] for m in calls)} en sortie, "
                       f"{sum(m['seconds'] for m in calls):.1f} s de LLM")


def main():
    """Construit la page et gère la conversation (mémoire via le thread_id)."""
    st.set_page_config(page_title="Agentic RAG cybersécurité", page_icon="🛡️", layout="wide")
    st.title("🛡️ Assistant cybersécurité TPE/PME : Agentic RAG")
    st.caption("Un orchestrateur délègue à trois agents : 📄 documents officiels, "
               "🗄️ base SQL (données fictives) et 🌐 Web.")

    if "thread_id" not in st.session_state:
        st.session_state.thread_id = str(uuid.uuid4())
        st.session_state.history = []

    with st.sidebar:
        st.markdown(f"**Modèle :** `{LLM_MODEL}`")
        st.markdown("**Architecture :** multi-agents (LangGraph)")
        if st.button("Nouvelle conversation"):
            st.session_state.thread_id = str(uuid.uuid4())
            st.session_state.history = []
        st.markdown("**Exemples :**\n- Combien de rançongiciels dans la base ?\n"
                    "- Que recommande l'ANSSI en cas d'hameçonnage ?\n"
                    "- Quelles sont les dernières actualités sur les rançongiciels ?")

    question = st.chat_input("Posez votre question")
    if question:
        try:
            with st.spinner("Les agents travaillent..."):
                state = ask_agent(question, st.session_state.thread_id)
            st.session_state.history.append((question, state))
        except Exception as error:
            st.error(f"Impossible de répondre : {error}")

    for question, state in st.session_state.history:
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            st.markdown(state["answer"])
            show_sources(state["sources"])
            show_trace(state)


if __name__ == "__main__":
    main()
