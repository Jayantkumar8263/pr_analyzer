import requests
from django.conf import settings
from sentence_transformers import SentenceTransformer


_model = None


def _get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    return _model


def embed_texts(texts: list[str]) -> list[list[float]]:
    model = _get_model()
    return model.encode(
        texts,
        normalize_embeddings=True,
        batch_size=32,
        show_progress_bar=False,
    ).tolist()


import time


def call_llm(prompt: str) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent"
    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    headers = {"x-goog-api-key": settings.GEMINI_API_KEY,
               "Content-Type": "application/json"}

    for attempt in range(4):
        resp = requests.post(url, headers=headers, json=payload, timeout=60)
        if resp.status_code in (429, 500, 502, 503, 504):
            time.sleep(5 * (attempt + 1))
            continue
        resp.raise_for_status()
        return resp.json()["candidates"][0]["content"]["parts"][0]["text"]

    resp.raise_for_status()


def build_prompt(question: str, chunks) -> str:
    blocks = []
    for c in chunks:
        label = f"{c.path}:{c.start_line}-{c.end_line}"
        if c.symbol:
            label += f" ({c.symbol})"
        blocks.append(f"### {label}\n{c.content}")
    context = "\n\n".join(blocks)

    return (
        "You are a code assistant explaining a GitHub repository.\n"
        "Rules:\n"
        "1. Answer using ONLY the code context below.\n"
        "2. Explain HOW the code works step by step, not just what it does.\n"
        "3. After each point, cite the single most relevant source as [path:start-end]. "
        "Do not repeat the same long list of citations.\n"
        "4. If the context is not enough, say exactly what is missing.\n\n"
        f"CONTEXT:\n{context}\n\nQUESTION: {question}"
    )


def answer_question(question: str, chunks) -> str:
    return call_llm(build_prompt(question, chunks))