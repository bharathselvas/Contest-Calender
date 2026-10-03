"""Cache abstraction with Upstash Redis and in-memory fallback."""

import json
import logging
import time
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

from upstash_redis import Redis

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
    """Upstash Redis cache backend."""

    def __init__(self) -> None:
        if not settings.upstash_redis_rest_url or not settings.upstash_redis_rest_token:
            raise ValueError("Upstash credentials not configured")
        self._client = Redis(
            url=settings.upstash_redis_rest_url,
            token=settings.upstash_redis_rest_token,
        )

    async def get(self, key: str) -> Any | None:
        try:
            data = self._client.get(key)
            if data:
                return json.loads(data)
        except Exception as e:
            logger.warning("Upstash cache get failed: %s", e)
        return None

    async def set(self, key: str, value: Any, ttl: int) -> None:
        try:
            self._client.set(key, json.dumps(value), ex=ttl)
        except Exception as e:
            logger.warning("Upstash cache set failed: %s", e)

    async def health_check(self) -> bool:
        try:
            result = self._client.ping()
            return bool(result)
        except Exception:
            return False


@asynccontextmanager
async def get_cache() -> AsyncGenerator[CacheBackend, None]:
    """Get the appropriate cache backend."""
    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        try:
            cache = UpstashCache()
            if await cache.health_check():
                logger.info("Using Upstash Redis cache")
                yield cache
                return
        except Exception as e:
            logger.warning("Upstash cache unavailable, falling back to memory: %s", e)

    logger.info("Using in-memory cache")
    yield MemoryCache()
