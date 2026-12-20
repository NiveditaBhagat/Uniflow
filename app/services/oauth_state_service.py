import secrets
import uuid

from app.core.redis import redis_client

STATE_TTL_SECONDS = 600  # 10 minutes


async def create_state(user_id: uuid.UUID, provider: str) -> str:
    state = secrets.token_urlsafe(32)
    await redis_client.set(
        f"oauth_state:{state}",
        f"{user_id}:{provider}",
        ex=STATE_TTL_SECONDS,
    )
    return state


async def consume_state(state: str) -> tuple[str, str] | None:
    value = await redis_client.getdel(f"oauth_state:{state}")
    if not value:
        return None
    user_id, provider = value.split(":", 1)
    return user_id, provider


# redis stores the state and user_id and provider something like this.
# key:    oauth_state:rduGK37ttsF0KCQMuIwxoJrbvexnI7xhvSyzm5QNccI
# value:  3f2a9c1e-5b7d-4e8a-9f10-2c4d6e8a0b12:github

