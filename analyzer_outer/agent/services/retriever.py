import math
import re
from agent.models import CodeChunk
import numpy as np
from agent.services.qa import embed_texts

STOP = {"the", "how", "does", "what", "why", "where", "work", "works", "this",
        "that", "with", "and", "for", "are", "can", "you", "explain", "function",
        "code", "repo", "about", "tell", "from", "into", "use", "used"}


def tokenize(question: str) -> set[str]:
    words = re.findall(r"[A-Za-z_][A-Za-z0-9_]*", question)
    return {w.lower() for w in words if len(w) > 2 and w.lower() not in STOP}


def search_chunks(repo_id: int, question: str, top_k: int = 8, exclude=()):
    query_vec = np.array(embed_texts([question])[0], dtype=np.float32)
    qnorm = query_vec / (np.linalg.norm(query_vec) + 1e-8)

    chunks = list(
        CodeChunk.objects.filter(repo_id=repo_id, embedding__isnull=False)
    )
    if not chunks:
        return []

    scored = []
    for c in chunks:
        v = np.array(c.embedding, dtype=np.float32)
        sim = float(np.dot(qnorm, v / (np.linalg.norm(v) + 1e-8)))
        scored.append((sim, c))

    scored.sort(key=lambda x: -x[0])
    return [c for _, c in scored[:top_k]]