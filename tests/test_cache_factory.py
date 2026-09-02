import pytest
from unittest.mock import AsyncMock, patch
from cache_backends.factory import get_cache_backend, verify_backend
from cache_backends.ttl_backend import TTLCacheBackend
from cache_backends.redis_backend import RedisCacheBackend


def test_get_cache_backend_returns_ttl_when_redis_url_unset(monkeypatch):
    """Test that get_cache_backend returns TTLCacheBackend when REDIS_URL is unset."""
    # Ensure REDIS_URL is not set
    monkeypatch.delenv("REDIS_URL", raising=False)
    backend = get_cache_backend()
    assert isinstance(backend, TTLCacheBackend)


def test_get_cache_backend_returns_ttl_when_redis_url_empty_string(monkeypatch):
    """Test that get_cache_backend returns TTLCacheBackend when REDIS_URL is empty string."""
    monkeypatch.setenv("REDIS_URL", "")
    backend = get_cache_backend()
    assert isinstance(backend, TTLCacheBackend)


def test_get_cache_backend_returns_redis_when_redis_url_non_empty(monkeypatch):
    """Test that get_cache_backend returns RedisCacheBackend when REDIS_URL is non-empty string."""
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    # Mock redis.asyncio.from_url to prevent any actual connection attempt
    with patch('cache_backends.redis_backend.redis.from_url') as mock_from_url:
        backend = get_cache_backend()
        assert isinstance(backend, RedisCacheBackend)
        # Verify that from_url was called with the provided URL
        mock_from_url.assert_called_once_with("redis://localhost:6379/0")


@pytest.mark.asyncio
async def test_verify_backend_is_noop_for_ttl_backend():
    """Test that verify_backend is a no-op for TTLCacheBackend (does not raise, no connection)."""
    backend = TTLCacheBackend()
    # This should not raise any exception
    await verify_backend(backend)


@pytest.mark.asyncio
async def test_verify_backend_calls_ping_on_redis_backend_and_propagates_exception(monkeypatch):
    """Test that verify_backend calls .ping() on RedisCacheBackend and propagates exception."""
    # Patch redis.from_url so ping() failures can be simulated on the mock client
    with patch('cache_backends.redis_backend.redis.from_url') as mock_from_url:
        mock_client = AsyncMock()
        mock_from_url.return_value = mock_client
        # Configure the mock's ping to raise a ConnectionError
        mock_client.ping.side_effect = ConnectionError("Redis is down")
        backend = RedisCacheBackend(redis_url="redis://localhost:6379/0")
        # Now call verify_backend and expect it to raise the same exception
        with pytest.raises(ConnectionError, match="Redis is down"):
            await verify_backend(backend)
        # Ensure ping was called
        mock_client.ping.assert_awaited_once()


@pytest.mark.asyncio
async def test_verify_backend_does_not_raise_when_redis_ping_succeeds(monkeypatch):
    """Test that verify_backend does not raise when RedisCacheBackend ping succeeds."""
    with patch('cache_backends.redis_backend.redis.from_url') as mock_from_url:
        mock_client = AsyncMock()
        # By default, the mock's ping will return normally (i.e., None)
        mock_from_url.return_value = mock_client
        backend = RedisCacheBackend(redis_url="redis://localhost:6379/0")
        # This should not raise
        await verify_backend(backend)
        mock_client.ping.assert_awaited_once()