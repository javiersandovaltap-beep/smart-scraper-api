import time
from typing import Any, Optional


class TTLCache:
    """Caché simple en memoria con tiempo de expiración (TTL)."""

    def __init__(self, default_ttl: int = 300):
        self._store: dict = {}
        self.default_ttl = default_ttl

    def get(self, key: str) -> Optional[Any]:
        if key not in self._store:
            return None
        value, expires_at = self._store[key]
        if time.time() > expires_at:
            del self._store[key]
            return None
        return value

    def set(self, key: str, value: Any, ttl: int = None) -> None:
        ttl = ttl or self.default_ttl
        self._store[key] = (value, time.time() + ttl)

    def clear(self) -> None:
        self._store.clear()


cache = TTLCache(default_ttl=300)  # 5 minutos por defecto
