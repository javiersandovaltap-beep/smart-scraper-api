import uvicorn
from fastapi import FastAPI, Query, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from contextlib import asynccontextmanager
from scrapers.quotes_scraper import QuotesScraper
from scrapers.price_scraper import PriceScraper
from models import APIResponse
from cache_backends.factory import get_cache_backend, verify_backend
from datetime import datetime
import structlog
import uuid
import time
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

# Configure structlog to output JSON
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer()
    ],
    wrapper_class=structlog.BoundLogger,
    logger_factory=structlog.PrintLoggerFactory(),
    cache_logger_on_first_use=False,
)

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: initialize cache backend and verify connectivity
    app.state.cache = get_cache_backend()
    await verify_backend(app.state.cache)
    yield
    # Shutdown: nothing to clean up for now


class Utf8CharsetMiddleware(BaseHTTPMiddleware):
    """Ensure all JSON responses include charset=utf-8 in Content-Type.

    Without this, PowerShell 5.1's Invoke-WebRequest (and other legacy
    .NET HttpWebResponse clients) decode JSON bodies as ISO-8859-1,
    producing mojibake for non-ASCII characters (e.g., 'é' shown as 'Ã©').
    """

    async def dispatch(self, request, call_next):
        response = await call_next(request)
        ct = response.headers.get("content-type", "")
        if ct.startswith("application/json") and "charset" not in ct:
            response.headers["content-type"] = "application/json; charset=utf-8"
        return response


class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Generate or retrieve request ID
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        start_time = time.time()

        # Process request
        response = await call_next(request)

        # Calculate duration
        duration_ms = int((time.time() - start_time) * 1000)

        # Log request details
        logger.info(
            "request_completed",
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            status=response.status_code,
            duration_ms=duration_ms
        )

        # Add request ID to response headers for tracing
        response.headers["X-Request-ID"] = request_id
        return response


app = FastAPI(
    title="Smart Scraper API",
    description="API REST para extracción de datos web en tiempo real.",
    version="1.0.0",
    lifespan=lifespan
)

# Rate limiting
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)
app.add_middleware(Utf8CharsetMiddleware)
app.add_middleware(LoggingMiddleware)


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
@limiter.limit("100/minute")
async def scrape_quotes(request: Request, pages: int = Query(default=1, ge=1, le=5, description="Páginas a scrapear")):
    cache_key = f"quotes_{pages}"
    cached = await request.app.state.cache.get(cache_key)
    if cached:
        return APIResponse(success=True, count=len(cached), data=cached, cached=True)

    scraper = QuotesScraper()
    try:
        quotes  = await scraper.get_quotes(pages=pages)
    except Exception as e:
        error_msg = str(e) or "unknown error"
        raise HTTPException(status_code=500, detail=f"Failed to scrape quotes: {error_msg}")
    data    = [q.model_dump() for q in quotes]
    await request.app.state.cache.set(cache_key, data, ttl=600)
    return APIResponse(success=True, count=len(data), data=data)


@app.get("/scrape/prices", response_model=APIResponse, tags=["Scrapers"])
@limiter.limit("100/minute")
async def scrape_price(request: Request, url: str = Query(..., description="URL del producto a scrapear")):
    # Input validation
    if not url.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="URL must start with http:// or https://")
    cache_key = f"price_{url}"
    cached = await request.app.state.cache.get(cache_key)
    if cached:
        return APIResponse(success=True, count=1, data=[cached], cached=True)

    scraper = PriceScraper()
    try:
        result  = await scraper.get_price(url)
    except Exception as e:
        error_msg = str(e) or "unknown error"
        raise HTTPException(status_code=500, detail=f"Failed to scrape price: {error_msg}")
    data    = result.model_dump()
    await request.app.state.cache.set(cache_key, data, ttl=300)
    return APIResponse(success=True, count=1, data=[data])


@app.post("/cache/clear", tags=["Cache"])
async def clear_cache(request: Request):
    await request.app.state.cache.clear()
    return {"cleared": True}


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)