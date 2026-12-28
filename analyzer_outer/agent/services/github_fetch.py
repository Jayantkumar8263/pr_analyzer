import io
import zipfile

import requests
from django.conf import settings

TEXT_EXTENSIONS = {".py", ".js", ".jsx", ".ts", ".tsx", ".html", ".css", ".md",
                   ".json", ".yml", ".yaml", ".txt", ".sql", ".sh", ".cfg", ".ini"}
MAX_FILE_BYTES = 200_000
SKIP_DIRS = {".git", "node_modules", "venv", ".venv", "__pycache__", "dist",
             "build", ".idea", ".vscode"}
API = "https://api.github.com"


def parse_repo_url(url: str):
    url = (url or "").strip().rstrip("/")
    if url.endswith(".git"):
        url = url[:-4]
    parts = url.split("github.com/")
    if len(parts) != 2:
        raise ValueError("Valid GitHub URL do, jaise https://github.com/owner/repo")
    seg = parts[1].split("/")
    if len(seg) < 2 or not seg[0] or not seg[1]:
        raise ValueError("URL mein owner aur repo dono chahiye")
    return seg[0], seg[1]


def _headers():
    h = {"Accept": "application/vnd.github+json"}
    if getattr(settings, "GITHUB_TOKEN", ""):
        h["Authorization"] = f"Bearer {settings.GITHUB_TOKEN}"
    return h


def download_repo_files(owner: str, name: str):
    r = requests.get(f"{API}/repos/{owner}/{name}", headers=_headers(), timeout=30)
    if r.status_code == 404:
        raise ValueError("Repo nahi mili, ya private hai (GITHUB_TOKEN check karo)")
    r.raise_for_status()
    branch = r.json().get("default_branch", "main")

    zip_url = f"https://codeload.github.com/{owner}/{name}/zip/refs/heads/{branch}"
    z = requests.get(zip_url, headers=_headers(), timeout=60)
    if z.status_code != 200:
        raise ValueError(f"ZIP download fail (status {z.status_code})")

    zf = zipfile.ZipFile(io.BytesIO(z.content))
    files = []
    for info in zf.infolist():
        if info.is_dir():
            continue
        parts = info.filename.split("/")
        if any(p in SKIP_DIRS for p in parts):
            continue
        ext = ("." + info.filename.rsplit(".", 1)[-1].lower()) if "." in info.filename else ""
        if ext not in TEXT_EXTENSIONS:
            continue
        if info.file_size > MAX_FILE_BYTES:
            continue
        try:
            text = zf.read(info).decode("utf-8")
        except UnicodeDecodeError:
            continue
        files.append(("/".join(parts[1:]), text))
    return files