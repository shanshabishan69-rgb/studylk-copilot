import os
import re

import streamlit as st
from dotenv import load_dotenv
from google import genai
from sentence_transformers import SentenceTransformer

from answer import PROMPT, TOP, latest_only
from search import MODEL_NAME, load_index, search

EXAMPLES = {
    "🎯 Z-score appeals": "What is the deadline to appeal after the minimum Z-scores are released?",
    "🔬 Grade 10 science": "What topics are in Grade 10 science?",
    "💰 Bursaries": "How many installments per year are allowed for bursary payments?",
}
QUICK_REPLIES = {
    "Hello! 👋 How can I help with your studies today?": {
        "hi", "hii", "hello", "hey", "good morning", "good evening", "வணக்கம்", "ආයුබෝවන්",
    },
    "You're welcome! 😊 Ask me anything else.": {
        "thanks", "thank you", "ok thanks", "நன்றி", "ස්තූතියි",
    },
}
SHORT_NAMES = {"ugc", "nie", "sjp", "ousl", "seusl", "mohe", "dtet", "ict", "faq", "cmb", "pdn", "al", "ol"}
AVATARS = {"user": "🧑‍🎓", "assistant": "🎓"}

st.set_page_config(page_title="StudyLK Copilot", page_icon="🎓", layout="centered")
load_dotenv()


@st.cache_resource(show_spinner="Loading documents...")
def load_resources():
    chunks, vectors = load_index()
    model = SentenceTransformer(MODEL_NAME)
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    return chunks, vectors, model, client


def quick_reply(question: str) -> str | None:
    simple = question.lower().strip(" !.,?")
    return next((reply for reply, words in QUICK_REPLIES.items() if simple in words), None)


def ask_gemini(client, prompt: str) -> str:
    response = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        contents=prompt,
    )
    return (response.text or "").strip()


def correct_spelling(client, question: str) -> str:
    fixed = ask_gemini(
        client,
        "Fix the spelling of this student's message. Keep the same language and meaning. "
        "Do not answer it. Return only the corrected message.\n\n" + question,
    )
    return fixed or question


def generate(question: str) -> tuple[str, list[dict]]:
    chunks, vectors, model, client = load_resources()
    fixed = correct_spelling(client, question)
    results = search(fixed, model, chunks, vectors, top=len(chunks))
    picked = [chunk for _, chunk in latest_only(results, fixed)[:TOP]]
    passages = "\n\n".join(
        f"[{n}] ({c['doc']}, page {c['page']})\n{c['text']}"
        for n, c in enumerate(picked, start=1)
    )
    text = ask_gemini(client, PROMPT.format(passages=passages, question=fixed))
    return text or "I couldn't write an answer. Please try rephrasing.", picked


def friendly_error(error: Exception) -> str:
    message = str(error)
    if "429" in message:
        return "⏳ The free limit was reached. Please wait a minute and try again."
    if "503" in message:
        return "⏳ The AI service is busy. Please try again shortly."
    return f"⚠️ Something went wrong: {message}"


def reply_to(question: str) -> dict:
    text, sources = quick_reply(question), []
    if text is None:
        try:
            with st.spinner("Searching the documents..."):
                text, sources = generate(question)
        except Exception as error:
            text = friendly_error(error)
    return {"role": "assistant", "text": text, "sources": sources}


def pretty_name(doc: str) -> str:
    words = re.sub(r"_(en|si|ta)$", "", doc).split("_")
    name = " ".join(w.upper() if w in SHORT_NAMES else w.capitalize() for w in words)
    return re.sub(r"(20\d\d) (\d\d)", r"\1/\2", name)


def cited_sources(message: dict) -> list[tuple[int, dict]]:
    cited = {
        int(number)
        for group in re.findall(r"\[([\d,\s]+)\]", message["text"])
        for number in re.findall(r"\d+", group)
    }
    return [(n, c) for n, c in enumerate(message.get("sources", []), start=1) if n in cited]


def show(message: dict) -> None:
    with st.chat_message(message["role"], avatar=AVATARS[message["role"]]):
        st.markdown(message["text"])
        used = cited_sources(message)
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
    st.write("A study helper for Sri Lankan students.")
    st.markdown("- School subjects\n- University admission\n- Scholarships and bursaries\n- Student handbooks")
    st.caption("🌐 English · தமிழ் · සිංහල")
    st.divider()
    st.button("🗑️ Clear chat", on_click=clear_chat, width="stretch")

st.title("🎓 StudyLK Copilot")
st.caption("Answers with sources. Check important dates in the official document.")

typed = st.chat_input("Ask your question...")
question = st.session_state.pop("pending", None) or typed

if not history and not question:
    st.subheader("👋 What would you like to know?")
    for column, (label, example) in zip(st.columns(len(EXAMPLES)), EXAMPLES.items()):
        column.button(label, help=example, on_click=pick_example, args=(example,), width="stretch")

for message in history:
    show(message)

if question:
    history.append({"role": "user", "text": question})
    show(history[-1])
    history.append(reply_to(question))
    show(history[-1])