import pytest
import asyncio
from cache_backends.ttl_backend import TTLCacheBackend


@pytest.fixture
def ttl_cache():
    return TTLCacheBackend(default_ttl=300)


@pytest.mark.asyncio
async def test_set_get_returns_same_object(ttl_cache):
    """Test that set and get return the same native Python object (dict)."""
    key = "test_key"
    value = {"foo": "bar", "num": 42}
    await ttl_cache.set(key, value, ttl=10)
    retrieved = await ttl_cache.get(key)
    assert retrieved == value
    assert isinstance(retrieved, dict)
    assert retrieved is value  # TTLCacheBackend stores the object directly, no serialization


@pytest.mark.asyncio
async def test_get_missing_key_returns_none(ttl_cache):
    """Test that get on a missing key returns None."""
    retrieved = await ttl_cache.get("non_existent_key")
    assert retrieved is None


@pytest.mark.asyncio
async def test_ttl_expiry(ttl_cache):
    """Test that TTL expiry works: after ttl seconds, get returns None and key is removed."""
    key = "expiring_key"
    value = "expires_soon"
    # Set a very short TTL
    await ttl_cache.set(key, value, ttl=1)
    # Immediately after setting, we should get the value
    retrieved = await ttl_cache.get(key)
    assert retrieved == value
    # Wait for the TTL to expire (plus a little buffer)
    await asyncio.sleep(1.2)
    # Now the key should be expired and return None
    retrieved = await ttl_cache.get(key)
    assert retrieved is None
    # Additionally, the internal store should not have the key anymore
    assert key not in ttl_cache._store


@pytest.mark.asyncio
async def test_clear_empties_store(ttl_cache):
    """Test that clear() empties the store and subsequent get() calls return None."""
    # Insert a couple of items
    await ttl_cache.set("key1", "value1", ttl=10)
    await ttl_cache.set("key2", "value2", ttl=10)
    # Verify they are there
    assert await ttl_cache.get("key1") == "value1"
    assert await ttl_cache.get("key2") == "value2"
    # Clear the cache
    await ttl_cache.clear()
    # Now both should return None
    assert await ttl_cache.get("key1") is None
    assert await ttl_cache.get("key2") is None
    # The internal store should be empty
    assert len(ttl_cache._store) == 0