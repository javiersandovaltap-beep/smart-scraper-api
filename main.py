import uvicorn
from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from scrapers.quotes_scraper import QuotesScraper
from scrapers.price_scraper import PriceScraper
from models import APIResponse
from cache import cache
from datetime import datetime

app = FastAPI(
    title="Smart Scraper API",
    description="API REST para extracción de datos web en tiempo real.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)


@app.get("/", tags=["Info"])
async def root():
    return {
        "name": "Smart Scraper API",
        "version": "1.0.0",
        "docs": "/docs",
        "endpoints": ["/scrape/quotes", "/scrape/prices", "/health"]
    }


@app.get("/health", tags=["Info"])
async def health():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


@app.get("/scrape/quotes", response_model=APIResponse, tags=["Scrapers"])
async def scrape_quotes(pages: int = Query(default=1, ge=1, le=5, description="Páginas a scrapear")):
    cache_key = f"quotes_{pages}"
    cached = cache.get(cache_key)
    if cached:
        return APIResponse(success=True, count=len(cached), data=cached, cached=True)

    scraper = QuotesScraper()
    try:
        quotes  = await scraper.get_quotes(pages=pages)
    except Exception as e:
        error_msg = str(e) or "unknown error"
        raise HTTPException(status_code=500, detail=f"Failed to scrape quotes: {error_msg}")
    data    = [q.model_dump() for q in quotes]
    cache.set(cache_key, data, ttl=600)
    return APIResponse(success=True, count=len(data), data=data)


@app.get("/scrape/prices", response_model=APIResponse, tags=["Scrapers"])
async def scrape_price(url: str = Query(..., description="URL del producto a scrapear")):
    # Input validation
    if not url.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="URL must start with http:// or https://")
    cache_key = f"price_{url}"
    cached = cache.get(cache_key)
    if cached:
        return APIResponse(success=True, count=1, data=[cached], cached=True)

    scraper = PriceScraper()
    try:
        result  = await scraper.get_price(url)
    except Exception as e:
        error_msg = str(e) or "unknown error"
        raise HTTPException(status_code=500, detail=f"Failed to scrape price: {error_msg}")
    data    = result.model_dump()
    cache.set(cache_key, data, ttl=300)
    return APIResponse(success=True, count=1, data=[data])


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
