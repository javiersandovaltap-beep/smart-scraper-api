from abc import ABC, abstractmethod
from typing import Optional, Any


class CacheBackend(ABC):
    """Abstract interface for cache backends."""

    @abstractmethod
    async def get(self, key: str) -> Optional[Any]:
        """Get a value by key. Returns None if not found or expired."""
        pass

    @abstractmethod
    async def set(self, key: str, value: Any, ttl: int) -> None:
        """Set a value with TTL in seconds."""
        pass

    @abstractmethod
    async def clear(self) -> None:
        """Clear all cached values."""
        pass