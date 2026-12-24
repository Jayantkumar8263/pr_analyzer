def chunk_file(path: str, text: str, size: int = 60, overlap: int = 10):
    lines = text.splitlines()
    chunks, start = [], 0
    while start < len(lines):
        end = min(start + size, len(lines))
        body = "\n".join(lines[start:end]).strip()
        if body:
            chunks.append({"path": path, "start_line": start + 1,
                           "end_line": end, "content": body})
        if end == len(lines):
            break
        start = end - overlap
    return chunks