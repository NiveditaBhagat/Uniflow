from datetime import datetime

from app.models.enums import Provider, PullRequestState

PR_STATES = {
    "OPEN": PullRequestState.OPEN,
    "MERGED": PullRequestState.MERGED,
    "DECLINED": PullRequestState.CLOSED,
    "SUPERSEDED": PullRequestState.CLOSED,
}


def _dt(value):
    return datetime.fromisoformat(value) if value else None


def _web_url(raw: dict):
    return ((raw.get("links") or {}).get("html") or {}).get("href")


def map_repo(raw: dict) -> dict:
    return {
        "provider": Provider.BITBUCKET,
        "external_id": raw["uuid"],
        "name": raw["name"],
        "full_name": raw["full_name"],
        "description": raw.get("description"),
        "is_private": raw.get("is_private", True),
        "default_branch": (raw.get("mainbranch") or {}).get("name"),
        "web_url": _web_url(raw),
        "provider_updated_at": _dt(raw.get("updated_on")),
    }


def map_commit(raw: dict) -> dict:
    author = raw.get("author") or {}
    user = author.get("user") or {}
    # author["raw"] looks like "Name <email>", so keep only the name part
    name = user.get("display_name") or (author.get("raw") or "").split("<")[0].strip() or None
    return {
        "provider": Provider.BITBUCKET,
        "sha": raw["hash"],
        "message": raw.get("message"),
        "author_name": name,
        "author_username": user.get("nickname"),
        "committed_at": _dt(raw.get("date")),
        "web_url": _web_url(raw),
    }


def map_pull_request(raw: dict) -> dict:
    state = PR_STATES.get(raw["state"], PullRequestState.CLOSED)
    source = ((raw.get("source") or {}).get("branch") or {}).get("name")
    target = ((raw.get("destination") or {}).get("branch") or {}).get("name")
    return {
        "provider": Provider.BITBUCKET,
        "external_id": str(raw["id"]),
        "number": raw["id"],
        "title": raw["title"],
        "description": raw.get("description"),
        "state": state,
        "author_username": (raw.get("author") or {}).get("nickname"),
        "source_branch": source,
        "target_branch": target,
        "web_url": _web_url(raw),
        "provider_created_at": _dt(raw.get("created_on")),
        "provider_updated_at": _dt(raw.get("updated_on")),
        "merged_at": _dt(raw.get("updated_on")) if state == PullRequestState.MERGED else None,
    }