
# The code is a one-time ticket
# What it does, step by step
# The user approves on GitHub.
# GitHub puts a short-lived code in the callback URL.
# Your server sends that code, together with your client secret, to GitHub in exchange_code.
# GitHub checks it and replies with the access token.

from typing import Annotated
import uuid

from fastapi import APIRouter, Depends, HTTPException,status
import httpx
from redis import RedisError
from sqlalchemy import select

from datetime import datetime, timedelta, timezone

from app.core.config import APP_BASE_URL
from app.core.database import get_db
from app.core.security import encrypt_token, get_current_user
from app.models.enums import IntegrationStatus, Provider
from app.models.integrations import Integration
from app.models.users import User
from app.providers.bitbucket.bitbucket_outh import BitbucketProvider
from app.providers.github.github_oauth import GitHubProvider
# from app.providers.gitlab.oauth import GitLabProvider
from app.schemas.integration_schema import IntegrationOut
from app.services.integration_service import ReconnectRequired
from app.services.oauth_state_service import consume_state, create_state
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.sync_services import import_activity, import_repos


router = APIRouter(prefix="/integrations", tags=["integrations"])

user_dependency = Annotated[User, Depends(get_current_user)]
db_dependency = Annotated[AsyncSession, Depends(get_db)]

PROVIDERS = {
    Provider.GITHUB: GitHubProvider(),
    Provider.BITBUCKET: BitbucketProvider(),
    
}


# @router.get("/{provider}/connect")
# async def connect(provider: Provider, current_user: user_dependency):
#     redirect_uri = f"{APP_BASE_URL}/integrations/{provider.value}/callback"
#     state = await create_state(current_user.id, provider.value)
#     url = PROVIDERS[provider].build_authorize_url(state, redirect_uri)
#     return {
#     "provider": provider.value,
#     "authorize_url": url,
# }

@router.get("/{provider}/connect")
async def connect(provider: Provider, current_user: user_dependency):
    p = PROVIDERS[provider]

    if not p.client_id:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"{provider.value} integration is not configured",
        )

    redirect_uri = f"{APP_BASE_URL}/integrations/{provider.value}/callback"

    try:
        state = await create_state(current_user.id, provider.value)
    except RedisError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Could not start the connection, please try again",
        )
    print("RE-directurl-->> ",redirect_uri)
    print("Authorization URL:", p.build_authorize_url(state, redirect_uri),)
    return {
        "provider": provider.value,
        "authorize_url": p.build_authorize_url(state, redirect_uri),
    }



@router.get("/{provider}/callback",include_in_schema=False)
async def callback(
    provider: Provider,
    db: db_dependency,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
):
    if error or not code or not state:
        raise HTTPException(status_code=400, detail="Authorization was denied or incomplete")
    
    print("Received state:", repr(state))
    saved = await consume_state(state)

    print("saved user ID:", saved)
    if not saved or saved[1] != provider.value:
        raise HTTPException(status_code=400, detail="Invalid or expired state")
    user_id = uuid.UUID(saved[0])

    p = PROVIDERS[provider]
    redirect_uri = f"{APP_BASE_URL}/integrations/{provider.value}/callback"
    print("RE-directurl-->> in callback-->  ",redirect_uri)
    try:
        token_data = await p.exchange_code(code, redirect_uri)
        print(token_data)
        account = await p.get_account(token_data["access_token"])
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except httpx.HTTPError:
        raise HTTPException(status_code=502, detail=f"Could not reach {provider.value}")

    result = await db.execute(
        select(Integration).where(
            Integration.user_id == user_id,
            Integration.provider == provider,
            Integration.external_account_id == account["id"],
        )
    )
    integration = result.scalar_one_or_none()
    if not integration:
        integration = Integration(
            user_id=user_id,
            provider=provider,
            external_account_id=account["id"],
        )
        db.add(integration)

    expires_in = token_data.get("expires_in")
    integration.external_username = account["username"]
    integration.encrypted_access_token = encrypt_token(token_data["access_token"])
    integration.encrypted_refresh_token = (
        encrypt_token(token_data["refresh_token"]) if token_data.get("refresh_token") else None
    )
    integration.token_expires_at = (
        datetime.now(timezone.utc) + timedelta(seconds=int(expires_in)) if expires_in else None
    )
    integration.scopes = token_data.get("scope")
    integration.status = IntegrationStatus.ACTIVE

    await db.commit()

    # if FRONTEND_URL:
    #     return RedirectResponse(f"{FRONTEND_URL}/settings/integrations?connected={provider.value}")
    return {"message": f"{provider.value} connected", "username": account["username"]}




@router.get("", response_model=list[IntegrationOut])
async def list_integrations(db: db_dependency, current_user: user_dependency):
    print("current-user&&&& ",current_user.id)
    result = await db.execute(
        select(Integration)
        .where(Integration.user_id == current_user.id)
        .order_by(Integration.created_at)
    )
    return result.scalars().all()


@router.delete("/{integration_id}", status_code=status.HTTP_204_NO_CONTENT)
async def disconnect_integration(
    integration_id: uuid.UUID,
    db: db_dependency,
    current_user: user_dependency,
):
    result = await db.execute(
        select(Integration).where(
            Integration.id == integration_id,
            Integration.user_id == current_user.id,
        )
    )
    integration = result.scalar_one_or_none()
    if not integration:
        raise HTTPException(status_code=404, detail="Integration not found")

    await db.delete(integration)
    await db.commit()


# @router.post("/{integration_id}/sync/repos")
# async def sync_repos(integration_id: uuid.UUID, db: db_dependency, current_user: user_dependency):
#     result = await db.execute(
#         select(Integration).where(
#             Integration.id == integration_id,
#             Integration.user_id == current_user.id,
#         )
#     )
#     integration = result.scalar_one_or_none()
#     if not integration or integration.provider != Provider.GITHUB:
#         raise HTTPException(status_code=404, detail="GitHub integration not found")
#     try:
#         count = await import_github_repos(db, integration)
#     except ReconnectRequired:
#         raise HTTPException(status_code=409, detail="Reconnect required")
#     except httpx.HTTPError:
#         raise HTTPException(status_code=502, detail="GitHub request failed")
#     return {"imported": count}


@router.post("/{integration_id}/sync")
async def sync_all(integration_id: uuid.UUID, db: db_dependency, current_user: user_dependency):
    result = await db.execute(
        select(Integration).where(
            Integration.id == integration_id,
            Integration.user_id == current_user.id,
        )
    )
    integration = result.scalar_one_or_none()
    if not integration:
        raise HTTPException(status_code=404, detail="Integration not found")
    try:
        repo_count = await import_repos(db, integration)
        activity = await import_activity(db, integration)
    except ReconnectRequired:
        raise HTTPException(status_code=409, detail="Reconnect required")
    except httpx.HTTPError:
        raise HTTPException(status_code=502, detail="Request failed")
    return {"repositories": repo_count, **activity}