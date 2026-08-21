import pytest
from unittest.mock import AsyncMock, Mock, patch
from scrapers.quotes_scraper import QuotesScraper
from models import Quote

@pytest.fixture
def scraper():
    return QuotesScraper()

@pytest.mark.asyncio
async def test_get_quotes_happy_path(scraper):
    """Test successful scraping of quotes."""
    # Mock HTML fixture with two quotes
    html = """
    <html>
        <body>
            <div class="quote">
                <span class="text">"The world as we have created it is a process of our thinking."</span>
                <small class="author">Albert Einstein</small>
                <div class="tags">
                    <a class="tag">change</a>
                    <a class="tag">deep-thoughts</a>
                    <a class="tag">thinking</a>
                    <a class="tag">world</a>
                </div>
            </div>
            <div class="quote">
                <span class="text">"It is our choices, Harry, that show what we truly are, far more than our abilities."</span>
                <small class="author">J.K. Rowling</small>
                <div class="tags">
                    <a class="tag">abilities</a>
                    <a class="tag">choices</a>
                </div>
            </div>
        </body>
    </html>
    """

    # Mock the page and its methods
    mock_page = AsyncMock()
    mock_page.content.return_value = html.encode('utf-8')
    mock_page.close = AsyncMock()

    # Patch the get_page method to return our mock page
    with patch.object(scraper, 'get_page', return_value=mock_page):
        # Also need to handle the async context manager (__aenter__, __aexit__)
        with patch.object(scraper, '__aenter__', AsyncMock(return_value=scraper), create=True):
            with patch.object(scraper, '__aexit__', AsyncMock(return_value=None), create=True):
                quotes = await scraper.get_quotes(pages=1)

    # Assertions
    assert len(quotes) == 2
    assert quotes[0].text == "The world as we have created it is a process of our thinking."
    assert quotes[0].author == "Albert Einstein"
    assert quotes[0].tags == ["change", "deep-thoughts", "thinking", "world"]
    assert quotes[1].text == "It is our choices, Harry, that show what we truly are, far more than our abilities."
    assert quotes[1].author == "J.K. Rowling"
    assert quotes[1].tags == ["abilities", "choices"]

@pytest.mark.asyncio
async def test_get_quotes_network_error(scraper):
    """Test handling of network errors (exception propagation)."""
    # Simulate a network error when getting the page
    with patch.object(scraper, 'get_page', side_effect=Exception("Network timeout")):
        with patch.object(scraper, '__aenter__', AsyncMock(return_value=scraper)):
            with patch.object(scraper, '__aexit__', AsyncMock(return_value=None)):
                with pytest.raises(Exception, match="Network timeout"):
                    await scraper.get_quotes(pages=1)

@pytest.mark.asyncio
async def test_get_quotes_parse_error(scraper):
    """Test handling of malformed HTML (no quotes found)."""
    # HTML with no quote elements
    html = "<html><body><div>No quotes here</div></body></html>"

    mock_page = AsyncMock()
    mock_page.content.return_value = html.encode('utf-8')
    mock_page.close = AsyncMock()

    with patch.object(scraper, 'get_page', return_value=mock_page):
        with patch.object(scraper, '__aenter__', AsyncMock(return_value=scraper)):
            with patch.object(scraper, '__aexit__', AsyncMock(return_value=None)):
                quotes = await scraper.get_quotes(pages=1)

    # Should return empty list when no quotes found
    assert quotes == []