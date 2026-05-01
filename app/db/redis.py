from collections.abc import AsyncGenerator

from redis.asyncio import Redis, from_url

from app.core.config import get_settings

_settings = get_settings()
redis_client: Redis = from_url(  # type: ignore[type-arg]
    _settings.redis_url,
    encoding="utf-8",
    decode_responses=True,
    socket_timeout=_settings.redis_timeout_seconds,
    socket_connect_timeout=_settings.redis_timeout_seconds,
)


async def get_redis() -> AsyncGenerator[Redis, None]:  # type: ignore[type-arg]
    """FastAPI dependency yielding the shared Redis client."""
    yield redis_client
