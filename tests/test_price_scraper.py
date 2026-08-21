import pytest
from unittest.mock import AsyncMock, Mock, patch
from scrapers.price_scraper import PriceScraper
from models import PriceResult


@pytest.fixture
def scraper():
    return PriceScraper()


@pytest.mark.asyncio
async def test_get_price_happy_path(scraper):
    """Test successful price extraction."""
    # Mock HTML fixture with price and title
    html = """
    <html>
        <body>
            <h1>Test Product Title</h1>
            <span class="price">$29.99</span>
        </body>
    </html>
    """

    # Mock the page and its methods
    mock_page = AsyncMock()
    mock_page.content.return_value = html.encode('utf-8')
    mock_page.close = AsyncMock()
    mock_page.wait_for_load_state = AsyncMock()

    # Patch the get_page method to return our mock page
    with patch.object(scraper, 'get_page', return_value=mock_page):
        # Also need to handle the async context manager (__aenter__, __aexit__)
        with patch.object(scraper, '__aenter__', AsyncMock(return_value=scraper), create=True):
            with patch.object(scraper, '__aexit__', AsyncMock(return_value=None), create=True):
                result = await scraper.get_price("https://example.com/product")

    # Assertions
    assert result is not None
    assert result.url == "https://example.com/product"
    assert result.title == "Test Product Title"
    assert result.price == "29.99"
    assert result.currency == "CLP"


@pytest.mark.asyncio
async def test_get_price_network_error(scraper):
    """Test handling of network errors (exception propagation)."""
    # Simulate a network error when getting the page
    with patch.object(scraper, 'get_page', side_effect=Exception("Network timeout")):
        with patch.object(scraper, '__aenter__', AsyncMock(return_value=scraper), create=True):
            with patch.object(scraper, '__aexit__', AsyncMock(return_value=None), create=True):
                with pytest.raises(Exception, match="Network timeout"):
                    await scraper.get_price("https://example.com/product")


@pytest.mark.asyncio
async def test_get_price_parse_error_no_price(scraper):
    """Test handling of malformed HTML (no price found)."""
    # HTML with no price elements
    html = "<html><body><h1>Product Title</h1><p>No price here</p></body></html>"

    mock_page = AsyncMock()
    mock_page.content.return_value = html.encode('utf-8')
    mock_page.close = AsyncMock()
    mock_page.wait_for_load_state = AsyncMock()

    with patch.object(scraper, 'get_page', return_value=mock_page):
        with patch.object(scraper, '__aenter__', AsyncMock(return_value=scraper), create=True):
            with patch.object(scraper, '__aexit__', AsyncMock(return_value=None), create=True):
                result = await scraper.get_price("https://example.com/product")

    # Should return None for price when not found
    assert result is not None
    assert result.url == "https://example.com/product"
    assert result.title == "Product Title"
    assert result.price is None
    assert result.currency is None