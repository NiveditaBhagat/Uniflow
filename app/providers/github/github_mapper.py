# 1.converts GitHub's JSON into  column names.

from datetime import datetime

from app.models.enums import Provider, PullRequestState


def _dt(value: str | None):
    return datetime.fromisoformat(value.replace("Z", "+00:00")) if value else None


def map_repo(raw: dict) -> dict:
    return {
        "provider": Provider.GITHUB,
        "external_id": str(raw["id"]),
        "name": raw["name"],
        "full_name": raw["full_name"],
        "description": raw.get("description"),
        "is_private": raw["private"],
        "default_branch": raw.get("default_branch"),
        "web_url": raw.get("html_url"),
        "provider_updated_at": _dt(raw.get("updated_at")),
    }


def map_commit(raw: dict) -> dict:
    commit = raw["commit"]
    author = raw.get("author") or {}          # GitHub account, can be null
    return {
        "provider": Provider.GITHUB,
        "sha": raw["sha"],
        "message": commit.get("message"),
        "author_name": (commit.get("author") or {}).get("name"),
        "author_username": author.get("login"),
        "committed_at": _dt((commit.get("committer") or {}).get("date")),
        "web_url": raw.get("html_url"),
    }


def map_pull_request(raw: dict) -> dict:
    if raw.get("merged_at"):
        state = PullRequestState.MERGED
    elif raw["state"] == "open":
        state = PullRequestState.OPEN
    else:
        state = PullRequestState.CLOSED
    return {
        "provider": Provider.GITHUB,
        "external_id": str(raw["id"]),
        "number": raw["number"],
        "title": raw["title"],
        "description": raw.get("body"),
        "state": state,
        "author_username": (raw.get("user") or {}).get("login"),
        "source_branch": raw["head"]["ref"],
        "target_branch": raw["base"]["ref"],
        "web_url": raw.get("html_url"),
        "provider_created_at": _dt(raw.get("created_at")),
        "provider_updated_at": _dt(raw.get("updated_at")),
        "merged_at": _dt(raw.get("merged_at")),
    }