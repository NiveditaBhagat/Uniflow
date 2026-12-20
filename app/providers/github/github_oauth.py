
# GitHub-specific OAuth implementation inheriting from OAuthProvider.

# Why:
#     Keeps GitHub URLs, scopes, and API calls separate from FastAPI routes so
#     adding GitLab later follows the exact same pattern.

# What it does:
#     Sets GitHub's authorize URL and scopes (`read:user`, `repo`), 







import httpx

from app.core.config import GITHUB_CLIENT_ID, GITHUB_CLIENT_SECRET
from app.providers.base import OAuthProvider


class GitHubProvider(OAuthProvider):
    name = "github"
    authorize_url = "https://github.com/login/oauth/authorize"
    token_url = "https://github.com/login/oauth/access_token"
    scopes = ["read:user", "repo"]
    client_id = GITHUB_CLIENT_ID
    client_secret = GITHUB_CLIENT_SECRET

    async def get_account(self, access_token: str) -> dict:
        async with httpx.AsyncClient() as client:
            res = await client.get(
                "https://api.github.com/user",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Accept": "application/vnd.github+json",
                },
            )
        res.raise_for_status()
        data = res.json()
        return {"id": str(data["id"]), "username": data["login"]}