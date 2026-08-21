# Roadmap

This document tracks planned improvements to the Smart Scraper API beyond the stabilized baseline (v1.0). Items are explicitly scoped and status-tracked here to avoid README drift (see B5 in SESSION_STATE.md). Nothing in this file should be described in README.md as "implemented" until it is merged and validated.

---

## Phase 4 -- Hardening (quality over same scope)

| ID | Item | Rationale | Acceptance criteria | Status |
|----|------|-----------|---------------------|--------|
| P4-1 | Add unit tests for scrapers (quotes, prices) | Current validation is manual (3-layer). Automated tests prevent regression on parser changes. | `pytest` runs with 0 failures; scrapers covered for happy path + network error + parse error cases. | planned |
| P4-2 | Add `/cache/clear` endpoint (POST) | `TTLCache.clear()` exists in code but cannot be invoked via HTTP (B8 in SESSION_STATE.md). | `POST /cache/clear` returns `{"cleared": true}`; subsequent requests to `/scrape/*` hit the source, not cache. | planned |
| P4-3 | Structured logging (JSON, per-request) | Current logs are ad-hoc. Structured logs enable debugging in production and log aggregation. | All requests log request_id, method, path, status, duration; logs are JSON-parseable. | planned |
| P4-4 | Rate limiting per client IP | Prevent abuse of the scraping API (excessive requests, DoS). | Configurable rate limit (e.g., 100 req/min/IP); 429 response when exceeded. | planned |
| P4-5 | Dockerfile + docker-compose for local dev | Simplify onboarding and ensure consistent runtime (Playwright deps, Python version). | `docker-compose up` runs the API with Playwright browsers installed; health endpoint responds. | planned |
| P4-6 | Persist cache to Redis (optional, behind feature flag) | In-memory cache does not survive restarts and does not scale across workers. | With `REDIS_URL` set, cache uses Redis; without it, falls back to in-memory TTLCache. | planned |

---

## Future -- Scope expansion (not yet prioritized)

| ID | Item | Rationale | Notes | Status |
|----|------|-----------|-------|--------|
| F-1 | Add `/scrape/jobs` endpoint (real job board scraping) | Originally mentioned in README but never implemented (B5). | Requires a real target site, robust selectors, and error handling. | backlog |
| F-2 | Async task queue (Celery/RQ) for scheduled scraping | Enable periodic scraping without blocking API requests. | Requires Redis/RabbitMQ, worker processes. | backlog |
| F-3 | API key authentication (per-client quotas) | Monetization / access control for external consumers. | Requires DB for keys, rate limits per key. | backlog |
| F-4 | Multiple source support per endpoint (e.g., `/scrape/prices?sources=amazon,walmart`) | Consolidate data from multiple e-commerce sites. | Requires per-source selectors, fallback logic. | backlog |

---

## Notes

- This file is intentionally separate from README.md. README.md describes what exists today; this file tracks what is planned.
- Before starting work on any item, update its status to `in-progress`. After merge and validation, update to `done`.
- If an item is deprioritized, move it to `backlog` or remove it -- do not leave it in `planned` indefinitely.