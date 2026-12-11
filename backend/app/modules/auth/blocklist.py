from typing import Optional
import redis.asyncio as aioredis

from app.core.config import settings


class TokenBlocklist:
    """Redis-backed JWT JTI blocklist."""

    def __init__(self) -> None:
        self._redis = aioredis.from_url(settings.REDIS_URL, decode_responses=True)

    async def add(self, jti: str, ttl_seconds: Optional[int] = None) -> None:
        ttl = ttl_seconds or (settings.REFRESH_TOKEN_EXPIRY_DAYS * 86400)
        await self._redis.set(name=f"blocklist:{jti}", value="1", ex=ttl)

    async def contains(self, jti: str) -> bool:
        val = await self._redis.get(f"blocklist:{jti}")
        return val is not None
