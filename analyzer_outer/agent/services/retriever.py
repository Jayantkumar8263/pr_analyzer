import math
import re
from agent.models import CodeChunk

STOP = {"the", "how", "does", "what", "why", "where", "work", "works", "this",
        "that", "with", "and", "for", "are", "can", "you", "explain", "function",
        "code", "repo", "about", "tell", "from", "into", "use", "used"}


def tokenize(question: str) -> set[str]:
    words = re.findall(r"[A-Za-z_][A-Za-z0-9_]*", question)
    return {w.lower() for w in words if len(w) > 2 and w.lower() not in STOP}


def search_chunks(repo_id: int, question: str, top_k: int = 8, exclude=()):
    terms = tokenize(question) - {e.lower() for e in exclude}
    chunks = list(CodeChunk.objects.filter(repo_id=repo_id))
    n = len(chunks)
    rows = [(c, c.content.lower(), c.path.lower()) for c in chunks]

    df = {t: sum(1 for _, text, _ in rows if t in text) for t in terms}

    scored = []
    for c, text, path in rows:
        score = 0.0
        for t in terms:
            if df[t] == 0:
                continue
            idf = math.log(1 + n / df[t])
            if "_" in t:
                idf *= 2
            count = text.count(t)
            if count:
                score += idf * (1 + math.log(count))
            if t in path:
                score += idf * 2
            if re.search(rf"\b(def|class|function)\s+{re.escape(t)}\b", text):
                score += idf * 5
        if score > 0:
            scored.append((score, c))
    scored.sort(key=lambda x: -x[0])
    return [c for _, c in scored[:top_k]]