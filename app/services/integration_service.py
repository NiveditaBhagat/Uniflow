# Checks whether the access token is still usable.
# Refreshes it when necessary.
# Prevents two simultaneous requests from refreshing the same rotating refresh token.




from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decrypt_token, encrypt_token
from app.models.enums import IntegrationStatus, Provider

from app.models.integrations import Integration
from app.providers.base import RefreshRejected
from app.providers.bitbucket.bitbucket_outh import BitbucketProvider
from app.providers.github.github_oauth import GitHubProvider


EXPIRY_MARGIN = timedelta(minutes=2)



PROVIDERS = {
    Provider.GITHUB: GitHubProvider(),
    Provider.BITBUCKET: BitbucketProvider(),
    
}

class ReconnectRequired(Exception):
    """The user has to go through the connect flow again."""


def _is_expiring(integration: Integration) -> bool:
    expires_at = integration.token_expires_at
    if expires_at is None:  # provider tokens that never expire
        return False
    return expires_at - datetime.now(timezone.utc) <= EXPIRY_MARGIN


#This is the function our repository, commit, and pull-request services will call before making external provider API requests.
async def get_valid_access_token(db: AsyncSession, integration: Integration) -> str:
    if integration.status != IntegrationStatus.ACTIVE:
        raise ReconnectRequired()

    if not _is_expiring(integration):
        return decrypt_token(integration.encrypted_access_token)

    # Lock the row so two simultaneous requests can't both refresh
    # (refresh tokens rotate, so the second one would fail).
    await db.refresh(integration, with_for_update=True) #requests a database row lock.

    if integration.status != IntegrationStatus.ACTIVE:
        await db.rollback()
        raise ReconnectRequired()

    if not _is_expiring(integration):  # another request refreshed it while we waited
        await db.commit()  # releases the lock
        return decrypt_token(integration.encrypted_access_token)

    if not integration.encrypted_refresh_token:
        integration.status = IntegrationStatus.NEEDS_REAUTH
        await db.commit()
        raise ReconnectRequired()

    provider = PROVIDERS[integration.provider]
    try:
        data = await provider.refresh_access_token(decrypt_token(integration.encrypted_refresh_token))
    except RefreshRejected:
        integration.status = IntegrationStatus.NEEDS_REAUTH
        await db.commit()
        raise ReconnectRequired()
    except Exception:  # network error, provider down, rate limit: keep the connection as it is
        await db.rollback()
        raise

    integration.encrypted_access_token = encrypt_token(data["access_token"])
    if data.get("refresh_token"):  # rotating providers send a new one each time
        integration.encrypted_refresh_token = encrypt_token(data["refresh_token"])
    expires_in = data.get("expires_in")
    integration.token_expires_at = (
        datetime.now(timezone.utc) + timedelta(seconds=int(expires_in)) if expires_in else None
    )
    if data.get("scope"):
        integration.scopes = data["scope"]

    await db.commit()
    return data["access_token"]