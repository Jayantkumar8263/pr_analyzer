from .qa import call_llm

MAX_PATCH_CHARS = 3000
MAX_TOTAL_CHARS = 30000


def build_pr_prompt(pr, files) -> str:
    parts, total = [], 0
    for f in files:
        header = f"### {f['filename']} ({f['status']}, +{f['additions']}/-{f['deletions']})"
        patch = (f.get("patch") or "")[:MAX_PATCH_CHARS]
        block = f"{header}\n{patch}"
        if total + len(block) > MAX_TOTAL_CHARS:
            parts.append(f"{header}\n(diff size limit ki wajah se skip)")
            continue
        parts.append(block)
        total += len(block)

    diff_text = "\n\n".join(parts)
    return (
        "You are a senior code reviewer. Summarize this pull request for a teammate.\n"
        "Use ONLY the information below. Cite files as [path] when making a claim.\n"
        "Format with these headings:\n"
        "1. What changed (2-4 bullets)\n"
        "2. Why (from the description; say 'not stated' if missing)\n"
        "3. Risky areas (what could break)\n"
        "4. Tests (were tests added or changed? if not, say so)\n"
        "5. What a reviewer should check\n\n"
        f"TITLE: {pr.title}\n"
        f"AUTHOR: {pr.author}\n"
        f"DESCRIPTION:\n{pr.body or '(empty)'}\n\n"
        f"CHANGED FILES AND DIFFS:\n{diff_text}"
    )


def summarize_pr(pr, files) -> str:
    return call_llm(build_pr_prompt(pr, files))