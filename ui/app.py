import os

import streamlit as st
from dotenv import load_dotenv
from google import genai
from sentence_transformers import SentenceTransformer

from answer import PROMPT, TOP, latest_only
from search import MODEL_NAME, load_index, search
load_dotenv()


@st.cache_resource
def load_resources():
    chunks, vectors = load_index()
    model = SentenceTransformer(MODEL_NAME)
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    return chunks, vectors, model, client


def ask(question: str) -> tuple[str, list[dict]]:
    chunks, vectors, model, client = load_resources()
    results = search(question, model, chunks, vectors, top=len(chunks))
    picked = [chunk for _, chunk in latest_only(results, question)[:TOP]]
    passages = "\n\n".join(
        f"[{n}] ({c['doc']}, page {c['page']})\n{c['text']}"
        for n, c in enumerate(picked, start=1)
    )
    response = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        contents=PROMPT.format(passages=passages, question=question),
    )
    return response.text, picked


def show(message: dict) -> None:
    with st.chat_message(message["role"]):
        st.markdown(message["text"])
        if message.get("sources"):
            with st.expander("Sources"):
                for n, chunk in enumerate(message["sources"], start=1):
                    st.markdown(f"**[{n}]** {chunk['doc']}, page {chunk['page']}")
                    st.text(chunk["text"][:300])


st.title("StudyLK Copilot")
st.caption("Ask in English, Tamil or Sinhala. Check important dates in the official document.")

history = st.session_state.setdefault("history", [])
for message in history:
    show(message)

question = st.chat_input("Ask about university admission, scholarships or handbooks")
if question:
    history.append({"role": "user", "text": question})
    show(history[-1])
    try:
        with st.spinner("Searching the documents..."):
            text, sources = ask(question)
        history.append({"role": "assistant", "text": text, "sources": sources})
    except Exception as error:
        history.append({"role": "assistant", "text": f"Something went wrong: {error}"})
    show(history[-1])