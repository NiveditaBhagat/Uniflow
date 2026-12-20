import httpx

from app.core.config import BITBUCKET_CLIENT_ID, BITBUCKET_CLIENT_SECRET
from app.providers.base import OAuthProvider, parse_refresh_response


class BitbucketProvider(OAuthProvider):
    name = "bitbucket"
    authorize_url = "https://bitbucket.org/site/oauth2/authorize"
    token_url = "https://bitbucket.org/site/oauth2/access_token"
    scopes = []   # set on the consumer in Bitbucket, not in the URL
    client_id = BITBUCKET_CLIENT_ID
    client_secret = BITBUCKET_CLIENT_SECRET


    async def exchange_code(self, code: str, redirect_uri: str) -> dict:
        async with httpx.AsyncClient() as client:
            res = await client.post(
                self.token_url,
                auth=(self.client_id, self.client_secret),   # Basic auth
                data={"grant_type": "authorization_code", 
                      "code": code,
                      "redirect_uri": redirect_uri
                      },
                headers={"Accept": "application/json"},
            )
        print("Bitbucket token status:", res.status_code)
        print("Bitbucket token response:", res.text)

        res.raise_for_status()
        data = res.json()
        print("Bitbucket token response:", data)
        if "access_token" not in data:
            raise ValueError(data.get("error_description") or data.get("error") or "Token exchange failed")
        data["scope"] = data.get("scope", "")   # so the callback saves it like the others
        return data
    


    async def refresh_access_token(self, refresh_token: str) -> dict:
        async with httpx.AsyncClient() as client:
            res = await client.post(
                self.token_url,
                auth=(self.client_id, self.client_secret),
                data={"grant_type": "refresh_token", "refresh_token": refresh_token},
                headers={"Accept": "application/json"},
            )
        data = parse_refresh_response(res)
        data["scope"] = data.get("scope")
        return data


    async def get_account(self, access_token: str) -> dict:
        async with httpx.AsyncClient() as client:
            res = await client.get(
                "https://api.bitbucket.org/2.0/user",
                headers={"Authorization": f"Bearer {access_token}"},
            )
        res.raise_for_status()
        data = res.json()
        print(data)   # temporary: remove after you see the field names
        return {
            "id": str(data["account_id"]),
            "username": data.get("nickname") or data.get("display_name"),
        }