
#OAuthProvider base class centralizes authorization URL building for both GitHub and GitLab using urlencode and space-separated scopes.

# Base class for OAuth providers (GitHub, GitLab, etc.).

# Why:
#     Avoids repeating the same OAuth login URL-building logic for every provider.

# What it does:
#     Stores common config (client_id, authorize_url, scopes) and builds the
#     redirect URL with `state` for CSRF protection.
# scopes are the specific permissions your app asks a user to grant when they connect their account (like GitHub or GitLab).
# urlencode turns the dictionary into a safe query string (client_id=...&redirect_uri=..., with special characters such as spaces and : escaped)






from urllib.parse import urlencode

import httpx




class RefreshRejected(Exception):
    """The provider rejected the refresh token (revoked or invalid)."""


# Error codes that mean "this refresh token is dead, the user must reconnect".
REJECTED_ERRORS = {"invalid_grant", "bad_refresh_token", "invalid_token"}


def parse_refresh_response(res: httpx.Response) -> dict:
    if res.status_code == 429 or res.status_code >= 500:
        res.raise_for_status()  # temporary problem, not the user's fault
    try:
        data = res.json()
    except ValueError:
        raise httpx.HTTPError("Provider returned a non-JSON response")
    if "access_token" in data:
        return data
    if data.get("error") in REJECTED_ERRORS:
        raise RefreshRejected(data.get("error_description") or data["error"])
    raise httpx.HTTPError(f"Unexpected refresh response: {data.get('error')}")


class OAuthProvider:
    name: str
    authorize_url: str
    token_url: str
    scopes: list[str]
    client_id: str
    client_secret: str


    # This is a placeholder in the shared base class. 
    # It says every provider must have a get_account method, but the base class doesn't know how to write it, because GitHub and BitBucket do it differently.
    async def get_account(self, access_token: str) -> dict:
        raise NotImplementedError

    def build_authorize_url(self, state: str, redirect_uri: str) -> str:
        params = {
            "client_id": self.client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            # "scope": " ".join(self.scopes),
            "state": state,
        }
        if self.scopes:
            params["scope"] = " ".join(self.scopes)
        return f"{self.authorize_url}?{urlencode(params)}"


    # It takes the one-time code and gives it to GitHub, along with your app's password, and gets back the access token.
    async def exchange_code(self, code: str, redirect_uri: str) -> dict:
        async with httpx.AsyncClient() as client:
            res = await client.post(
                self.token_url,
                data={
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "code": code,
                    "redirect_uri": redirect_uri,
                    "grant_type": "authorization_code",
                },
                headers={"Accept": "application/json"},
            )
        data = res.json()
        if "access_token" not in data:
            raise ValueError(data.get("error_description") or data.get("error") or "Token exchange failed")
        return data

    
    async def refresh_access_token(self, refresh_token: str) -> dict:
        async with httpx.AsyncClient() as client:
            res = await client.post(
                self.token_url,
                data={
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "refresh_token": refresh_token,
                    "grant_type": "refresh_token",
                },
                headers={"Accept": "application/json"},
            )
        return parse_refresh_response(res)