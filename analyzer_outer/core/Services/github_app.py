import time
import jwt # It is a python liberary it creates tokens and allows the verification of the tokens, it is used to create a JWT token for authenticating with the GitHub API.
import requests
from django.conf import settings

API = "https://api.github.com"

HEADERS = {
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}# it is the header that we send with our requests to the GitHub API, it specifies that we want to receive responses in JSON format and that we are using a specific version of the GitHub API, Accept GitHub ko batata hai ki hume standard JSON response chahiye, X-GitHub-Api-Version ye batata hai ki hum GitHub API ke kaunse version ko use kar rahe hai, is case me 2022-11-28 version ko use kar rahe hai.

def make_app_jwt() -> str: # Tis function generates a JWT and returns it as a string, it is used to authenticate with the GitHub API as a GitHub App.
    private_key = settings.GITHUB_PRIVATE_KEY_PATH.read_text()
    now = int(time.time())
    payload = {
        "iat": now - 60,
        "exp": now + 9 * 60,
        "iss": settings.GITHUB_CLIENT_ID,
    }
    return jwt.encode(payload, private_key, algorithm="RS256")


def get_installation_token(installation_id: int) -> str:
    resp = requests.post(
        f"{API}/app/installations/{installation_id}/access_tokens",
        headers={**HEADERS, "Authorization": f"Bearer {make_app_jwt()}"},
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json()["token"]


def list_installation_repos(installation_id: int) -> list[dict]:
    token = get_installation_token(installation_id)
    resp = requests.get(
        f"{API}/installation/repositories",
        headers={**HEADERS, "Authorization": f"Bearer {token}"},
        params={"per_page": 100},
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json()["repositories"]