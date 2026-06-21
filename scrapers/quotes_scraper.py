from bs4 import BeautifulSoup
from .base_scraper import BaseScraper
from models import Quote
from typing import List


class QuotesScraper(BaseScraper):
    """Scraper de quotes.toscrape.com — sitio de práctica oficial."""

    BASE_URL = "https://quotes.toscrape.com"

    async def get_quotes(self, pages: int = 1) -> List[Quote]:
        quotes = []
        async with self:
            for page_num in range(1, pages + 1):
                url  = f"{self.BASE_URL}/page/{page_num}/"
                page = await self.get_page(url)
                html = await page.content()
                await page.close()

                soup = BeautifulSoup(html, "html.parser")
                for item in soup.select(".quote"):
                    text   = item.select_one(".text").get_text(strip=True).strip('"\u201c\u201d')
                    author = item.select_one(".author").get_text(strip=True)
                    tags   = [t.get_text(strip=True) for t in item.select(".tag")]
                    quotes.append(Quote(text=text, author=author, tags=tags))

        return quotes
