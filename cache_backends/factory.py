import os
from typing import Optional
from .base import CacheBackend
from .ttl_backend import TTLCacheBackend
from .redis_backend import RedisCacheBackend
import structlog


logger = structlog.get_logger()


def get_cache_backend() -> CacheBackend:
    """Factory function to get the appropriate cache backend based on REDIS_URL.

    Returns:
        CacheBackend: RedisCacheBackend if REDIS_URL is set and non-empty,
                     otherwise TTLCacheBackend
    """
    redis_url = os.getenv("REDIS_URL")
    if redis_url and redis_url.strip():
        logger.info("redis_backend_selected")
        return RedisCacheBackend(redis_url)
    else:
        logger.info("ttl_backend_selected")
        return TTLCacheBackend()


async def verify_backend(backend: CacheBackend) -> None:
    """Verify the cache backend connectivity.

    For RedisCacheBackend, performs a real connectivity check via PING.
    For TTLCacheBackend, this is a no-op.

    Args:
        backend: The cache backend to verify

    Raises:
        Exception: If the backend is RedisCacheBackend and PING fails
    """
    if isinstance(backend, RedisCacheBackend):
        # Perform Redis PING check
        await backend.ping()
        logger.info("redis_backend_verified")
    # For TTLCacheBackend, no verification needed