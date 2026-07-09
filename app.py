"""
Agentic QA Assistant — Streamlit chat UI.

Run with:
    streamlit run app.py
"""

import streamlit as st

from src import agent, vector_store, config

st.set_page_config(page_title="Agentic QA Assistant", page_icon="🧪", layout="wide")

st.title("🧪 Agentic QA Assistant")
st.caption(
    f"RAG-powered test case generator · embeddings: `{config.EMBEDDING_MODEL}` "
    f"· generation: `{config.GENERATION_MODEL}` (via Ollama)"
)

# --- Sidebar: index status + rebuild button ---
with st.sidebar:
    st.header("Knowledge Base")
    try:
        collection = vector_store.get_or_create_collection()
        chunk_count = collection.count()
        st.success(f"Index ready — {chunk_count} chunks")
    except Exception as e:
        chunk_count = 0
        st.warning("Index not built yet.")

    if st.button("🔄 Rebuild index from knowledge_base/"):
        with st.spinner("Embedding documents..."):
            vector_store.build_index(reset=True)
        st.success("Index rebuilt.")
        st.rerun()

    st.divider()
    st.markdown(
        "**Try prompts like:**\n"
        "- Generate test cases for the UI login page\n"
        "- Give me negative and security test cases for the signup form\n"
        "- Write test cases for the checkout page\n"
        "- Test cases for forgot password flow"
    )

# --- Chat state ---
if "messages" not in st.session_state:
    st.session_state.messages = []

# --- Render history ---
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("trace"):
            with st.expander("🔎 Agent trace"):
                for step in msg["trace"]:
                    st.write("•", step)

# --- Chat input ---
user_query = st.chat_input("Ask me to generate test cases for a UI feature...")

if user_query:
    st.session_state.messages.append({"role": "user", "content": user_query})
    with st.chat_message("user"):
        st.markdown(user_query)

    with st.chat_message("assistant"):
        if chunk_count == 0:
            st.error(
                "The knowledge base index is empty. Click **Rebuild index** "
                "in the sidebar first."
            )
        else:
            with st.spinner("Planning test categories and retrieving context..."):
                try:
                    result = agent.run(user_query)
                    st.markdown(result["report_markdown"])
                    with st.expander("🔎 Agent trace"):
                        for step in result["trace"]:
                            st.write("•", step)
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": result["report_markdown"],
                        "trace": result["trace"],
                    })
                except Exception as e:
                    error_msg = (
                        f"⚠️ Error: {e}\n\n"
                        "Make sure Ollama is running (`ollama serve`) and both "
                        f"models are pulled:\n\n"
                        f"```\nollama pull {config.EMBEDDING_MODEL}\n"
                        f"ollama pull {config.GENERATION_MODEL}\n```"
                    )
                    st.error(error_msg)
                    st.session_state.messages.append({"role": "assistant", "content": error_msg})
