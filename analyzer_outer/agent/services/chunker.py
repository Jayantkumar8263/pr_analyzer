from tree_sitter import Language, Parser
import tree_sitter_python as tspython

PY_LANGUAGE = Language(tspython.language())
_parser = Parser(PY_LANGUAGE)
MAX_LINES = 150


def line_chunks(path, lines, start=0, end=None, size=60, overlap=10, symbol=""):
    end = len(lines) if end is None else end
    chunks, s = [], start
    while s < end:
        e = min(s + size, end)
        body = "\n".join(lines[s:e]).strip()
        if body:
            chunks.append({"path": path, "start_line": s + 1, "end_line": e,
                           "content": body, "symbol": symbol})
        if e == end:
            break
        s = e - overlap
    return chunks


def _span(node):
    s, e = node.start_point[0], node.end_point[0]
    if node.end_point[1] == 0 and e > s:
        e -= 1
    return s, e


def _unwrap(node):
    if node.type == "decorated_definition":
        return node.child_by_field_name("definition")
    return node


def _name(node):
    inner = _unwrap(node)
    n = inner.child_by_field_name("name") if inner is not None else None
    return n.text.decode("utf8") if n else ""


def _emit(path, lines, s, e, symbol):
    if e - s + 1 <= MAX_LINES:
        body = "\n".join(lines[s:e + 1]).strip()
        if not body:
            return []
        return [{"path": path, "start_line": s + 1, "end_line": e + 1,
                 "content": body, "symbol": symbol}]
    return line_chunks(path, lines, s, e + 1, symbol=symbol)


def _chunk_class(path, lines, node):
    s, e = _span(node)
    cname = _name(node)
    if e - s + 1 <= MAX_LINES:
        return _emit(path, lines, s, e, cname)

    body = _unwrap(node).child_by_field_name("body")
    methods = [c for c in body.children
               if _unwrap(c) is not None and _unwrap(c).type == "function_definition"]
    if not methods:
        return _emit(path, lines, s, e, cname)

    out = _emit(path, lines, s, _span(methods[0])[0] - 1, cname)
    for m in methods:
        ms, me = _span(m)
        out += _emit(path, lines, ms, me, f"{cname}.{_name(m)}")
    return out


def chunk_python(path, text):
    text = text.replace("\r\n", "\n")
    lines = text.split("\n")
    root = _parser.parse(text.encode("utf8")).root_node
    out, pending = [], []

    def flush():
        if not pending:
            return
        s, e = pending[0][0], pending[-1][1]
        body = "\n".join(lines[s:e + 1]).strip()
        pending.clear()
        if len(body.split("\n")) >= 2:
            out.extend(_emit(path, lines, s, e, "<module>"))

    for node in root.children:
        inner = _unwrap(node)
        kind = inner.type if inner is not None else ""
        if kind == "function_definition":
            flush()
            s, e = _span(node)
            out += _emit(path, lines, s, e, _name(node))
        elif kind == "class_definition":
            flush()
            out += _chunk_class(path, lines, node)
        else:
            pending.append(_span(node))
    flush()
    return out


def chunk_file(path, text):
    if path.endswith(".py"):
        try:
            chunks = chunk_python(path, text)
            if chunks:
                return chunks
        except Exception:
            pass
    return line_chunks(path, text.replace("\r\n", "\n").split("\n"))