import requests
from django.conf import settings


def call_llm(prompt: str) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent"
    resp = requests.post(
        url,
        headers={"x-goog-api-key": settings.GEMINI_API_KEY,
                 "Content-Type": "application/json"},
        json={"contents": [{"parts": [{"text": prompt}]}]},
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()["candidates"][0]["content"]["parts"][0]["text"]


def build_prompt(question: str, chunks) -> str:
    context = "\n\n".join(
        f"### {c.path}:{c.start_line}-{c.end_line}\n{c.content}" for c in chunks
    )
    return (
        "You are a code assistant. Answer the question using ONLY the code context below. "
        "After each claim, cite the source like [path:start-end]. "
        "If the context is not enough, say so clearly.\n\n"
        f"CONTEXT:\n{context}\n\nQUESTION: {question}"
    )


def answer_question(question: str, chunks) -> str:
    return call_llm(build_prompt(question, chunks))