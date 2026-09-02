import pytest
from unittest.mock import AsyncMock, Mock, patch
import json
from datetime import datetime
from cache_backends.redis_backend import RedisCacheBackend


@pytest.fixture
def mock_redis_client():
    """Create a mock redis.asyncio client with AsyncMock methods."""
    mock = AsyncMock()
    # We'll set up the methods as needed in each test
    return mock


@pytest.fixture
def redis_backend(mock_redis_client):
    """Create a RedisCacheBackend with a mocked redis client."""
    # Patch redis.asyncio.from_url to return our mock client
    with patch('cache_backends.redis_backend.redis.from_url', return_value=mock_redis_client):
        backend = RedisCacheBackend(redis_url="redis://localhost:6379/0")
        # The backend's _client is now our mock
        yield backend, mock_redis_client


@pytest.mark.asyncio
async def test_set_calls_client_with_prefixed_key_and_json_value(redis_backend):
    """Test that set() calls the mocked client's set with prefixed key, JSON value, and ex=ttl."""
    backend, mock_client = redis_backend
    key = "test_key"
    value = {"foo": "bar"}
    ttl = 10

    await backend.set(key, value, ttl=ttl)

    # Build the expected prefixed key
    expected_key = f"scraper:{key}"
    # The value should be a JSON string
    expected_value = json.dumps(value)
    # Check that client.set was called with the expected arguments
    mock_client.set.assert_awaited_once_with(
        expected_key, expected_value, ex=ttl
    )


@pytest.mark.asyncio
async def test_set_with_datetime_serializes_to_iso_format(redis_backend):
    """Test that set() with a datetime value serializes to ISO format string."""
    backend, mock_client = redis_backend
    key = "datetime_key"
    dt = datetime(2026, 9, 2, 12, 0, 0)
    value = {"timestamp": dt}
    ttl = 10

    await backend.set(key, value, ttl=ttl)

    # The JSON string should contain the ISO representation of the datetime
    expected_key = f"scraper:{key}"
    # We can capture the argument passed to set
    args, kwargs = mock_client.set.call_args
    serialized_value = args[1]  # second positional argument
    # Deserialize to check the content
    parsed = json.loads(serialized_value)
    assert parsed["timestamp"] == dt.isoformat()
    # Also check that ex=ttl was passed
    assert kwargs.get("ex") == ttl


@pytest.mark.asyncio
async def test_get_returns_deserialized_object_when_client_returns_json_string(redis_backend):
    """Test that get() returns the deserialized Python object when mock returns JSON string."""
    backend, mock_client = redis_backend
    key = "get_key"
    original_value = {"foo": "bar", "num": 42}
    json_string = json.dumps(original_value)

    # Configure the mock get to return the JSON string
    mock_client.get.return_value = json_string

    retrieved = await backend.get(key)

    # Check that client.get was called with the prefixed key
    expected_key = f"scraper:{key}"
    mock_client.get.assert_awaited_once_with(expected_key)
    # The retrieved value should be the original Python object
    assert retrieved == original_value
    assert isinstance(retrieved, dict)


@pytest.mark.asyncio
async def test_get_returns_none_when_client_returns_none(redis_backend):
    """Test that get() returns None when the mocked client's get returns None."""
    backend, mock_client = redis_backend
    key = "missing_key"

    # Configure the mock get to return None
    mock_client.get.return_value = None

    retrieved = await backend.get(key)

    # Check that client.get was called with the prefixed key
    expected_key = f"scraper:{key}"
    mock_client.get.assert_awaited_once_with(expected_key)
    # The retrieved value should be None
    assert retrieved is None


@pytest.mark.asyncio
async def test_clear_iterates_scan_results_and_deletes_each_key(redis_backend):
    """Test that clear() iterates scan_iter results and deletes each key with scraper:* pattern."""
    backend, mock_client = redis_backend
    # Create an async generator function that yields test keys
    async def mock_scan_iter(match=None):
        yield b'scraper:key1'
        yield b'scraper:key2'

    # Use a plain Mock (not AsyncMock) for scan_iter so that calling it returns the
    # async generator directly (not a coroutine), while still recording call arguments
    mock_client.scan_iter = Mock(side_effect=mock_scan_iter)

    await backend.clear()

    # Check that scan_iter was called with the correct match pattern
    mock_client.scan_iter.assert_called_once_with(match="scraper:*")
    # Check that delete was called for each key
    assert mock_client.delete.await_count == 2
    mock_client.delete.assert_any_await(b'scraper:key1')
    mock_client.delete.assert_any_await(b'scraper:key2')


@pytest.mark.asyncio
async def test_ping_returns_without_error_when_mock_succeeds(redis_backend):
    """Test that ping() returns without error when the mock's ping succeeds."""
    backend, mock_client = redis_backend
    # By default, the mock's ping will return an AsyncMock that returns nothing (i.e., None)
    # We don't need to configure it further.

    # This should not raise
    await backend.ping()
    mock_client.ping.assert_awaited_once()


@pytest.mark.asyncio
async def test_ping_propagates_exception_when_mock_raises_connection_error(redis_backend):
    """Test that ping() propagates the exception when the mock's ping raises a ConnectionError."""
    backend, mock_client = redis_backend
    # Configure the mock's ping to raise a ConnectionError
    mock_client.ping.side_effect = ConnectionError("Cannot connect to Redis")

    # The call to ping should raise the same exception
    with pytest.raises(ConnectionError, match="Cannot connect to Redis"):
        await backend.ping()
    mock_client.ping.assert_awaited_once()