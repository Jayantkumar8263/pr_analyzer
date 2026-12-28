import requests
from django.conf import settings
from sentence_transformers import SentenceTransformer
import time
import requests
from django.conf import settings

_model = None


def _get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    return _model


def embed_texts(texts, model="gemini-embedding-001", batch_size=100):
    key = settings.GEMINI_API_KEY
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:batchEmbedContents"
    out = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i:i + batch_size]
        body = {"requests": [
            {"model": f"models/{model}",
             "content": {"parts": [{"text": t[:8000]}]}}
            for t in batch
        ]}
        for attempt in range(5):
            r = requests.post(url, params={"key": key}, json=body, timeout=120)
            if r.status_code == 429:
                time.sleep(2 * (attempt + 1))
                continue
            r.raise_for_status()
            break
        out.extend([e["values"] for e in r.json()["embeddings"]])
    return out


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