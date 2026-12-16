import os
import re

import streamlit as st
from dotenv import load_dotenv
from google import genai
from sentence_transformers import SentenceTransformer

from answer import PROMPT, TOP, latest_only
from search import MODEL_NAME, load_index, search

EXAMPLES = [
    "What is the deadline to appeal after the minimum Z-scores are released?",
    "What is the maximum number of Uni-Codes I can mark in my application?",
    "How many installments per year are allowed for bursary payments?",
]
SHORT_NAMES = {"ugc", "nie", "sjp", "ousl", "seusl", "mohe", "dtet", "ict", "faq", "cmb", "pdn"}

st.set_page_config(page_title="StudyLK Copilot", page_icon="🎓", layout="centered")
load_dotenv()


@st.cache_resource(show_spinner="Loading documents...")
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


def pretty_name(doc: str) -> str:
    words = re.sub(r"_(en|si|ta)$", "", doc).split("_")
    name = " ".join(w.upper() if w in SHORT_NAMES else w.capitalize() for w in words)
    return re.sub(r"(20\d\d) (\d\d)", r"\1/\2", name)


def show(message: dict) -> None:
    avatar = "🧑‍🎓" if message["role"] == "user" else "🎓"
    with st.chat_message(message["role"], avatar=avatar):
        st.markdown(message["text"])
        cited = {
            int(number)
            for group in re.findall(r"\[([\d,\s]+)\]", message["text"])
            for number in re.findall(r"\d+", group)
        }
        used = [
            (n, chunk)
            for n, chunk in enumerate(message.get("sources", []), start=1)
            if n in cited
        ]
        if used:
            st.caption("📚 Sources")
            for n, chunk in used:
                with st.expander(f"[{n}] {pretty_name(chunk['doc'])} · page {chunk['page']}"):
                    st.text(chunk["text"][:500])


def pick_example(text: str) -> None:
    st.session_state["pending"] = text


def clear_chat() -> None:
    st.session_state["history"] = []


history = st.session_state.setdefault("history", [])

with st.sidebar:
    st.header("🎓 StudyLK Copilot")
    st.write("Answers from Sri Lankan university admission, scholarship and handbook documents.")
    st.subheader("Try asking")
    for example in EXAMPLES:
        st.button(example, on_click=pick_example, args=(example,), width="stretch")
    st.divider()
    st.button("🗑️ Clear chat", on_click=clear_chat, width="stretch")

st.title("🎓 StudyLK Copilot")
st.caption("Ask in English, Tamil or Sinhala. Check important dates in the official document.")

typed = st.chat_input("Type your question here...")
question = st.session_state.pop("pending", None) or typed

if not history and not question:
    st.info("👋 Hello! Type a question below, or pick one from the sidebar.")

for message in history:
    show(message)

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