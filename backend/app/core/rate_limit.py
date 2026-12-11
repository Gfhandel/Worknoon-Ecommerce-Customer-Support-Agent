import logging
import time
from collections import defaultdict
from fastapi import HTTPException, Request, status
import redis.asyncio as aioredis

from app.core.config import settings

logger = logging.getLogger(__name__)

_redis_client: aioredis.Redis | None = None
_memory_buckets: dict[str, list[float]] = defaultdict(list)


def _get_redis() -> aioredis.Redis | None:
    global _redis_client
    if _redis_client is None and settings.REDIS_URL:
        try:
            _redis_client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
        except Exception:
            return None
    return _redis_client


def rate_limit(scope: str, max_requests: int, window_seconds: int = 60):
    """FastAPI dependency enforcing per-IP sliding/fixed-window rate limits via Redis (with in-memory fallback)."""

    async def _dependency(request: Request) -> None:
        client_ip = request.client.host if request.client else "unknown"
        bucket_key = f"ratelimit:{scope}:{client_ip}"
        client = _get_redis()

        if client is not None:
            try:
                count = await client.incr(bucket_key)
                if count == 1:
                    await client.expire(bucket_key, window_seconds)
                if count > max_requests:
                    raise HTTPException(
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                        detail=f"Rate limit exceeded for {scope}. Please try again in {window_seconds}s.",
                        headers={"Retry-After": str(window_seconds)},
                    )
                return
            except HTTPException:
                raise
            except Exception as exc:
                logger.warning("Redis rate limiter unavailable (%s); falling back to in-memory.", exc)

        now = time.monotonic()
        cutoff = now - window_seconds
        timestamps = [ts for ts in _memory_buckets[bucket_key] if ts > cutoff]
        if len(timestamps) >= max_requests:
            _memory_buckets[bucket_key] = timestamps
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded for {scope}. Please try again in {window_seconds}s.",
                headers={"Retry-After": str(window_seconds)},
            )
        timestamps.append(now)
        _memory_buckets[bucket_key] = timestamps

    return _dependency
