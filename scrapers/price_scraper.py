from bs4 import BeautifulSoup
from .base_scraper import BaseScraper
from models import PriceResult
import re


class PriceScraper(BaseScraper):
    """Extrae precios y títulos de productos desde cualquier URL de e-commerce."""

    PRICE_SELECTORS = [
        "[class*='price']", "[class*='Price']", "[id*='price']",
        ".price", "#price", "span[itemprop='price']",
        "[data-price]", ".product-price", ".sale-price",
        ".price-current", ".price_fallback", ".price--sale", ".price-value",
        "[class*='price-sale']", "[class*='price-current']",
        "meta[itemprop='price']", "[data-price-amount]"
    ]

    TITLE_SELECTORS = [
        "h1", "[class*='product-title']", "[class*='product-name']",
        "[itemprop='name']", ".title"
    ]

    async def get_price(self, url: str) -> PriceResult:
        async with self:
            page = await self.get_page(url)
            await page.wait_for_load_state("networkidle")
            html = await page.content()
            await page.close()

        soup  = BeautifulSoup(html, "html.parser")
        title = self._extract_first(soup, self.TITLE_SELECTORS)
        price_raw = self._extract_first(soup, self.PRICE_SELECTORS)
        if price_raw is None:
            # Fallback: look for any text node that contains a currency indicator and extract a price-like pattern
            for text_node in soup.find_all(text=True):
                text = text_node.strip()
                if '$' in text or 'USD' in text.upper() or 'CLP' in text.upper():
                    # Try to find a pattern like $123.45 or 123.45 USD
                    match = re.search(r'[\$\s]*\d+[.,]?\d*', text)
                    if match:
                        price_raw = match.group(0)
                        break
        price, currency = self._parse_price(price_raw)

        return PriceResult(url=url, title=title, price=price, currency=currency)

    def _extract_first(self, soup, selectors):
        for sel in selectors:
            el = soup.select_one(sel)
            if el:
                # Prefer attribute values for common price-related markup
                if el.has_attr('content'):
                    return el['content'].strip()
                if el.has_attr('data-price'):
                    return el['data-price']
                if el.has_attr('data-price-amount'):
                    return el['data-price-amount']
                return el.get_text(strip=True)
        return None

    def _parse_price(self, raw: str):
        if not raw:
            return None, None
        currency = "CLP" if "$" in raw else "USD" if "USD" in raw else "?"
        price = re.sub(r"[^\d.,]", "", raw)
        return price, currency
