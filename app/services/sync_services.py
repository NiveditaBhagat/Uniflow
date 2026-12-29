from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession


from app.models.commit import Commit
from app.models.enums import Provider
from app.models.integrations import Integration
from app.models.pull_request import PullRequest
from app.models.repository import Repository


from app.providers.bitbucket import bitbucket_client, bitbucket_mapper
from app.providers.github import github_client
from app.providers.github import github_mapper
from app.providers.github.github_mapper import map_commit, map_pull_request, map_repo
from app.services.integration_service import get_valid_access_token


PROVIDER_MODULES = {
    Provider.GITHUB: (github_client, github_mapper),
    Provider.BITBUCKET: (bitbucket_client, bitbucket_mapper),
}

async def save_repositories(db: AsyncSession, integration_id, rows: list[dict]) -> int:
    # 1. Remove duplicates: GitHub can list the same repo twice while paging,
    #    so keep only one row per external_id.
    unique_rows = {}
    for row in rows:
        unique_rows[row["external_id"]] = row

    if not unique_rows:
        return 0

    # 2. Add the fields every row needs before saving.
    now = datetime.now(timezone.utc)
    values = []
    for row in unique_rows.values():
        row["integration_id"] = integration_id
        row["synced_at"] = now
        values.append(row)

    # 3. Insert new repos, update the ones that already exist.
    stmt = insert(Repository).values(values)
    stmt = stmt.on_conflict_do_update(
        index_elements=["integration_id", "external_id"],
        set_={
            "name": stmt.excluded.name,
            "full_name": stmt.excluded.full_name,
            "description": stmt.excluded.description,
            "is_private": stmt.excluded.is_private,
            "default_branch": stmt.excluded.default_branch,
            "web_url": stmt.excluded.web_url,
            "provider_updated_at": stmt.excluded.provider_updated_at,
            "synced_at": now,
            "updated_at": now,
        },
    )
    await db.execute(stmt)
    await db.commit()
    return len(values)


# async def import_github_repos(db: AsyncSession, integration: Integration) -> int:
#     token = await get_valid_access_token(db, integration)
#     raw_repos = await github_client.list_repos(token)

#     rows = []
#     for raw_repo in raw_repos:
#         rows.append(map_repo(raw_repo))

#     return await save_repositories(db, integration.id, rows)


async def save_commits(db: AsyncSession, repository_id, rows: list[dict]) -> int:
    unique_rows = {}
    for row in rows:
        unique_rows[row["sha"]] = row
    if not unique_rows:
        return 0

    now = datetime.now(timezone.utc)
    values = []
    for row in unique_rows.values():
        row["repository_id"] = repository_id
        row["synced_at"] = now
        values.append(row)

    # A commit never changes (its sha is its identity), so existing ones are left alone.
    stmt = insert(Commit).values(values)
    stmt = stmt.on_conflict_do_nothing(index_elements=["repository_id", "sha"])
    await db.execute(stmt)
    await db.commit()
    return len(values)


async def save_pull_requests(db: AsyncSession, repository_id, rows: list[dict]) -> int:
    unique_rows = {}
    for row in rows:
        unique_rows[row["external_id"]] = row
    if not unique_rows:
        return 0

    now = datetime.now(timezone.utc)
    values = []
    for row in unique_rows.values():
        row["repository_id"] = repository_id
        row["synced_at"] = now
        values.append(row)

    # A PR does change (title, state, merge time), so existing ones are updated.
    stmt = insert(PullRequest).values(values)
    stmt = stmt.on_conflict_do_update(
        index_elements=["repository_id", "external_id"],
        set_={
            "number": stmt.excluded.number,
            "title": stmt.excluded.title,
            "description": stmt.excluded.description,
            "state": stmt.excluded.state,
            "author_username": stmt.excluded.author_username,
            "source_branch": stmt.excluded.source_branch,
            "target_branch": stmt.excluded.target_branch,
            "web_url": stmt.excluded.web_url,
            "provider_updated_at": stmt.excluded.provider_updated_at,
            "merged_at": stmt.excluded.merged_at,
            "synced_at": now,
        },
    )
    await db.execute(stmt)
    await db.commit()
    return len(values)


# async def import_github_activity(db: AsyncSession, integration: Integration) -> dict:
#     token = await get_valid_access_token(db, integration)

#     result = await db.execute(select(Repository).where(Repository.integration_id == integration.id))
#     repos = result.scalars().all()

#     commit_count = 0
#     pr_count = 0
#     for repo in repos:
#         raw_commits = await github_client.list_commits(token, repo.full_name)
#         commit_rows = []
#         for raw in raw_commits:
#             commit_rows.append(map_commit(raw))
#         commit_count += await save_commits(db, repo.id, commit_rows)

#         raw_prs = await github_client.list_pull_requests(token, repo.full_name)
#         pr_rows = []
#         for raw in raw_prs:
#             pr_rows.append(map_pull_request(raw))
#         pr_count += await save_pull_requests(db, repo.id, pr_rows)

#     return {"commits": commit_count, "pull_requests": pr_count}


async def import_repos(db: AsyncSession, integration: Integration) -> int:
    client, mapper = PROVIDER_MODULES[integration.provider]
    token = await get_valid_access_token(db, integration)

    rows = []
    for raw in await client.list_repos(token):
        rows.append(mapper.map_repo(raw))
    return await save_repositories(db, integration.id, rows)


async def import_activity(db: AsyncSession, integration: Integration) -> dict:
    client, mapper = PROVIDER_MODULES[integration.provider]
    token = await get_valid_access_token(db, integration)

    result = await db.execute(select(Repository).where(Repository.integration_id == integration.id))
    repos = result.scalars().all()

    commit_count = 0
    pr_count = 0
    for repo in repos:
        commit_rows = []
        for raw in await client.list_commits(token, repo.full_name):
            commit_rows.append(mapper.map_commit(raw))
        commit_count += await save_commits(db, repo.id, commit_rows)

        pr_rows = []
        for raw in await client.list_pull_requests(token, repo.full_name):
            pr_rows.append(mapper.map_pull_request(raw))
        pr_count += await save_pull_requests(db, repo.id, pr_rows)

    return {"commits": commit_count, "pull_requests": pr_count}