import time
from typing import Optional, Any
from .base import CacheBackend


class TTLCacheBackend(CacheBackend):
    """TTL cache backend that wraps the same logic as the existing root cache.py TTLCache class."""

    def __init__(self, default_ttl: int = 300):
        self._store: dict = {}
        self.default_ttl = default_ttl

    async def get(self, key: str) -> Optional[Any]:
        if key not in self._store:
            return None
        value, expires_at = self._store[key]
        if time.time() > expires_at:
            del self._store[key]
            return None
        return value

    async def set(self, key: str, value: Any, ttl: int = None) -> None:
        ttl = ttl or self.default_ttl
        self._store[key] = (value, time.time() + ttl)

    async def clear(self) -> None:
        self._store.clear()