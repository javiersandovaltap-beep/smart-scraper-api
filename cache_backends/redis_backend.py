"""Redis cache backend implementation."""

import json
from datetime import datetime
from typing import Any, Optional

import redis.asyncio as redis

from .base import CacheBackend


class RedisCacheBackend(CacheBackend):
    """Redis cache backend using redis.asyncio."""

    def __init__(self, redis_url: str) -> None:
        """Initialize Redis client from URL."""
        self._client = redis.from_url(redis_url)
        self._key_prefix = "scraper:"

    def _make_key(self, key: str) -> str:
        """Apply key prefix."""
        return f"{self._key_prefix}{key}"

    async def get(self, key: str) -> Optional[Any]:
        """Get a value by key, deserializing from JSON."""
        prefixed_key = self._make_key(key)
        raw_value = await self._client.get(prefixed_key)
        if raw_value is None:
            return None
        return json.loads(raw_value)

    async def set(self, key: str, value: Any, ttl: int) -> None:
        """Set a value with TTL, serializing to JSON."""
        prefixed_key = self._make_key(key)
        serialized_value = json.dumps(
            value, default=lambda o: o.isoformat() if isinstance(o, datetime) else str(o)
        )
        await self._client.set(prefixed_key, serialized_value, ex=ttl)

    async def clear(self) -> None:
        """Clear all keys with the scraper prefix."""
        # Use scan_iter to avoid blocking KEYS command
        async for key in self._client.scan_iter(match=f"{self._key_prefix}*"):
            await self._client.delete(key)

    async def ping(self) -> None:
        """Verify connectivity to the Redis server. Raises if unreachable."""
        await self._client.ping()