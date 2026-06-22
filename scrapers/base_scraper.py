from playwright.async_api import async_playwright, Browser, Page
from typing import Optional
import asyncio


class BaseScraper:
    """Clase base con Playwright. Todos los scrapers heredan de esta."""

    def __init__(self, headless: bool = True, timeout: int = 15000):
        self.headless  = headless
        self.timeout   = timeout
        self._browser: Optional[Browser] = None

    async def __aenter__(self):
        self._playwright = await async_playwright().start()
        self._browser    = await self._playwright.chromium.launch(
            headless=self.headless,
            args=["--no-sandbox", "--disable-setuid-sandbox"]
        )
        return self

    async def __aexit__(self, *args):
        try:
            if self._browser:
                await self._browser.close()
        except Exception:
            pass
        try:
            await self._playwright.stop()
        except Exception:
            pass

    async def get_page(self, url: str) -> Page:
        """Abre una nueva página y navega a la URL dada."""
        page = await self._browser.new_page()
        await page.set_extra_http_headers({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
        })
        await page.goto(url, wait_until="domcontentloaded", timeout=self.timeout)
        return page
