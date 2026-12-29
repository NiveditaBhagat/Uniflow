import httpx

API = "https://api.github.com"


def _headers(access_token: str) -> dict:
    return {
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

#GitHub data-fetching function for Uniflow. 
# It retrieves repositories belonging to the authenticated GitHub user using their OAuth access token.
# 1. Receives a GitHub access token.
# 2. Calls GitHub's repositories API.
# 3. Retrieves up to 100 repositories per request.
# 4. Follows pagination links to retrieve additional pages.
# 5. Returns all retrieved repositories as a list of dictionaries.
async def list_repos(access_token: str, max_pages: int = 10) -> list[dict]:
    repos = []
    url = f"{API}/user/repos"
    params = {"per_page": 100, "sort": "updated"}
    async with httpx.AsyncClient(timeout=30) as client:
        for _ in range(max_pages):
            res = await client.get(url, headers=_headers(access_token), params=params)
            res.raise_for_status()
            repos.extend(res.json())
            next_url = res.links.get("next", {}).get("url")
            if not next_url:
                break
            url, params = next_url, None   # the next URL already contains its query string
    return repos



async def _get_pages(url: str, access_token: str, params: dict, max_pages: int) -> list[dict]:
    items = []
    async with httpx.AsyncClient(timeout=30) as client:
        for _ in range(max_pages):
            res = await client.get(url, headers=_headers(access_token), params=params)
            if res.status_code in (404, 409):      # repo gone, or an empty repo
                break
            if res.status_code == 403 and res.headers.get("X-RateLimit-Remaining") != "0":
                break                               # blocked repo (e.g. SAML-protected): skip it
            res.raise_for_status()                  # a rate-limit 403 still raises
            items.extend(res.json())
            next_url = res.links.get("next", {}).get("url")
            if not next_url:
                break
            url, params = next_url, None
    return items


async def list_commits(access_token: str, full_name: str, max_pages: int = 1) -> list[dict]:
    return await _get_pages(f"{API}/repos/{full_name}/commits", access_token, {"per_page": 100}, max_pages)


async def list_pull_requests(access_token: str, full_name: str, max_pages: int = 1) -> list[dict]:
    params = {"state": "all", "sort": "updated", "direction": "desc", "per_page": 100}
    return await _get_pages(f"{API}/repos/{full_name}/pulls", access_token, params, max_pages)