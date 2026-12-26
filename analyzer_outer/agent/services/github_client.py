import requests
from django.conf import settings

API = "https://api.github.com"


def _headers():
    h = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if settings.GITHUB_TOKEN:
        h["Authorization"] = f"Bearer {settings.GITHUB_TOKEN}"
    return h


def list_open_prs(owner: str, name: str, limit: int = 30) -> list[dict]:
    r = requests.get(
        f"{API}/repos/{owner}/{name}/pulls",
        headers=_headers(),
        params={"state": "open", "per_page": limit},
        timeout=30,
    )
    if r.status_code == 404:
        raise ValueError("Repo nahi mili, ya wo private hai")
    r.raise_for_status()
    return r.json()


def get_pr_files(owner: str, name: str, number: int, max_pages: int = 3) -> list[dict]:
    files = []
    for page in range(1, max_pages + 1):
        r = requests.get(
            f"{API}/repos/{owner}/{name}/pulls/{number}/files",
            headers=_headers(),
            params={"per_page": 100, "page": page},
            timeout=30,
        )
        r.raise_for_status()
        batch = r.json()
        files.extend(batch)
        if len(batch) < 100:
            break
    return files


def list_repos(per_page: int = 100) -> list[dict]:
    if not settings.GITHUB_TOKEN:
        raise ValueError("GITHUB_TOKEN .env mein set nahi hai")
    r = requests.get(
        f"{API}/user/repos",
        headers=_headers(),
        params={
            "per_page": per_page,
            "sort": "updated",
            "affiliation": "owner,collaborator,organization_member",
        },
        timeout=30,
    )
    r.raise_for_status()
    return r.json()