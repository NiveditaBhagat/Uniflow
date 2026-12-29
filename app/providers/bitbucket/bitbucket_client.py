import httpx

API = "https://api.bitbucket.org/2.0"


def _headers(access_token: str) -> dict:
    return {"Authorization": f"Bearer {access_token}", "Accept": "application/json"}


async def _get_pages(url: str, access_token: str, params: dict, max_pages: int) -> list[dict]:
    items = []
    async with httpx.AsyncClient(timeout=30) as client:
        for _ in range(max_pages):
            res = await client.get(url, headers=_headers(access_token), params=params)
            if res.status_code in (403, 404):   # no access, or an empty repo: skip it
                break
            res.raise_for_status()
            data = res.json()
            items.extend(data.get("values", []))
            url = data.get("next")              # Bitbucket puts the next page's URL in the body
            if not url:
                break
            params = None                       # the next URL already has its query string
    return items


async def list_workspaces(access_token: str) -> list[dict]:
    items = await _get_pages(f"{API}/user/workspaces", access_token, {"pagelen": 100}, 3)
    workspaces = []
    for item in items:
        workspaces.append(item.get("workspace", item))   # the slug is inside "workspace"
    return workspaces


async def list_repos(access_token: str, max_pages: int = 10) -> list[dict]:
    repos = []
    workspaces = await list_workspaces(access_token)
    print("BITBUCKET WORKSPACES:", [w.get("slug") for w in workspaces])   # temporary
    for workspace in workspaces:
        slug = workspace["slug"]
        repos.extend(
            await _get_pages(f"{API}/repositories/{slug}", access_token, {"pagelen": 100}, max_pages)
        )
    return repos


async def list_commits(access_token: str, full_name: str, max_pages: int = 1) -> list[dict]:
    return await _get_pages(f"{API}/repositories/{full_name}/commits", access_token, {"pagelen": 100}, max_pages)


async def list_pull_requests(access_token: str, full_name: str, max_pages: int = 1) -> list[dict]:
    params = {"state": ["OPEN", "MERGED", "DECLINED", "SUPERSEDED"], "pagelen": 50, "sort": "-updated_on"}
    return await _get_pages(f"{API}/repositories/{full_name}/pullrequests", access_token, params, max_pages)