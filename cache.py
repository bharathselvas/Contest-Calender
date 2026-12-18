"""Cache abstraction with Upstash Redis and in-memory fallback."""

import json
import logging
import time
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

from upstash_redis.asyncio import Redis

from config import settings

logger = logging.getLogger(__name__)


class CacheBackend:
    """Base cache backend interface."""

    async def get(self, key: str) -> Any | None:
        raise NotImplementedError

    async def set(self, key: str, value: Any, ttl: int) -> None:
        raise NotImplementedError

    async def health_check(self) -> bool:
        raise NotImplementedError


class MemoryCache(CacheBackend):
    """In-memory cache fallback."""

    def __init__(self) -> None:
        self._data: dict[str, tuple[Any, float]] = {}

    async def get(self, key: str) -> Any | None:
        if key in self._data:
            value, expires = self._data[key]
            if time.time() < expires:
                return value
            del self._data[key]
        return None

    async def set(self, key: str, value: Any, ttl: int) -> None:
        self._data[key] = (value, time.time() + ttl)

    async def health_check(self) -> bool:
        return True


class UpstashCache(CacheBackend):
    """Upstash Redis cache backend (async client, so it never blocks the loop).

    If Upstash fails, reads and writes go to an in-memory cache instead.
    """

    def __init__(self, fallback: CacheBackend) -> None:
        if not settings.upstash_redis_rest_url or not settings.upstash_redis_rest_token:
            raise ValueError("Upstash credentials not configured")
        self._client = Redis(
            url=settings.upstash_redis_rest_url,
            token=settings.upstash_redis_rest_token,
        )
        self._fallback = fallback

    async def get(self, key: str) -> Any | None:
        try:
            data = await self._client.get(key)
        except Exception as e:
            logger.warning("Upstash cache get failed, using memory: %s", e)
            return await self._fallback.get(key)
        return json.loads(data) if data else None

    async def set(self, key: str, value: Any, ttl: int) -> None:
        try:
            await self._client.set(key, json.dumps(value), ex=ttl)
        except Exception as e:
            logger.warning("Upstash cache set failed, using memory: %s", e)
            await self._fallback.set(key, value, ttl)

    async def health_check(self) -> bool:
        try:
            return bool(await self._client.ping())
        except Exception:
            return False


_memory_cache = MemoryCache()
_upstash_cache: UpstashCache | None = None


def _get_backend() -> CacheBackend:
    """Return the process-wide cache backend, creating it once."""
    global _upstash_cache  # noqa: PLW0603
    if not (settings.upstash_redis_rest_url and settings.upstash_redis_rest_token):
        return _memory_cache
    if _upstash_cache is None:
        try:
            _upstash_cache = UpstashCache(fallback=_memory_cache)
            logger.info("Using Upstash Redis cache")
        except Exception as e:
            logger.warning("Upstash cache unavailable, falling back to memory: %s", e)
            return _memory_cache
    return _upstash_cache


@asynccontextmanager
async def get_cache() -> AsyncGenerator[CacheBackend, None]:
    """Get the shared cache backend."""
    yield _get_backend()
