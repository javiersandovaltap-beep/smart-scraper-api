# SESSION_STATE.md

> Single source of truth for project state. Any new AI coding session MUST read this file first.

**Last updated:** 2026-09-02
**Phase:** Baseline stabilization -- COMPLETE and tagged. Phase 4 (hardening) -- COMPLETE: P4-1 through P4-6 done and validated. See `ROADMAP.md`.

---

## Project snapshot

- **Type:** FastAPI REST scraping API (real-time)
- **Stack:** FastAPI + Playwright + BeautifulSoup4 + Pydantic v2 + uvicorn + in-memory TTLCache
- **Python:** 3.14.x
- **OS:** Windows 10/11. User's interactive shell: PowerShell 5.1 (not PowerShell 7+).
  The AI agent's Bash tool runs Git Bash.
- **Server command:** `python -m uvicorn main:app --host 0.0.0.0 --port 8000`
  - Note: `uvicorn` is NOT in PATH. Must use `python -m uvicorn`.
- **Console code page:** 65001 (UTF-8) -- confirmed via `chcp`.

## Endpoints (current, validated)

| Method | Path                          | Status      | Notes                                              |
|--------|-------------------------------|-------------|-----------------------------------------------------|
| GET    | `/`                           | working     | Returns name, version, endpoints list              |
| GET    | `/health`                     | working     | `{"status":"healthy","timestamp":"..."}`           |
| GET    | `/scrape/quotes?pages=N`      | working     | `1 <= N <= 5`, scrapes quotes.toscrape.com          |
| GET    | `/scrape/prices?url=...`      | working     | Basic URL validation; `price` may be null           |
| POST   | `/cache/clear`                | working     | Clears the in-memory TTL cache; returns `{"cleared": true}` |

## Fixes applied (baseline history)

### Baseline commit
- `models.py`: `Quote.tags` uses `Field(default_factory=list)`
- `models.py`: `PriceResult.scraped_at` and `APIResponse.scraped_at` use `Field(default_factory=datetime.now)`
- `main.py`: both scraper endpoints wrap calls in `try/except` + `HTTPException(500)`
- `main.py`: both endpoints use `error_msg = str(e) or "unknown error"`
- `main.py`: `/scrape/prices` validates URL starts with `http://` or `https://`
- `main.py`: `/scrape/quotes` enforces `1 <= pages <= 5`

### Encoding fix (B1)
- `main.py`: added `Utf8CharsetMiddleware` that forces `Content-Type: application/json; charset=utf-8`
  on all JSON responses. Root cause was a client-side decoding bug, not a server bug (see B1 below).

### Workflow discipline
- `CLAUDE.md` and `AGENTS.md` rewritten with concrete environment rules, two-strike rule,
  3-layer validation, and lessons learned.
- `.gitignore` added, covering local agent session state and one-off scripts.

### Dead code and dependency cleanup (B4, B6)
- `models.py`: removed dead `JobOffer` class (defined but never imported or used).
- `requirements.txt`: removed unused dependencies that were installed but never imported.
  Current dependencies: fastapi, uvicorn[standard], playwright, beautifulsoup4, pydantic.

### Scraper hardening (B3, B2)
- `scrapers/base_scraper.py`: replaced a truncated User-Agent string with a full, current
  browser UA string.
- `scrapers/base_scraper.py`: wrapped `__aexit__` cleanup steps in try/except. Each step
  (browser close, playwright stop) is now independent -- if one fails, the other still runs.

### Documentation alignment (B5, B9)
- `README.md`: rewritten to match actual code. Removed references to endpoints and modules
  that were never implemented. Corrected the install/run command.
- `SESSION_STATE.md`: rewritten in ASCII-only content after a prior automated edit
  corrupted UTF-8 encoding in this file (see B9).

### In Phase 4 commit (P4-1)
- Added unit tests for `quotes_scraper.py` and `price_scraper.py` with happy path, network error, and parse error scenarios. Tests use mocked HTML fixtures and do not make real network calls. `pytest` runs with 0 failures.

### In Phase 4 commit (P4-2)
- Added `POST /cache/clear` endpoint that calls `cache.clear()` and returns `{"cleared": true}`. Endpoint is tagged under "Cache" in OpenAPI docs.

### In Phase 4 commit (P4-3)
- Added structured JSON logging per request using `structlog`. Each request logs a single JSON line with fields: `request_id`, `method`, `path`, `status`, `duration_ms`. Logs are ISO-timestamped and parseable.

### In Phase 4 commit (P4-4)
- Added per-IP rate limiting using `slowapi` (100 req/min to `/scrape/*` endpoints, `/health` exempt). Returns HTTP 429 with JSON body when limit exceeded. In-memory storage (Redis is a separate future item, P4-6).

### In Phase 4 commit (P4-5)
- Added `Dockerfile` and `docker-compose.yml`. Base image `python:3.14-slim`; Playwright browsers installed via `playwright install --with-deps chromium`. `docker compose build` completes cleanly (0 errors, ~287s including Chromium download).
- Added `.dockerignore` excluding `venv/`, `__pycache__`, `*.pyc`, `.git`, `.claude`, `.env`/`.env.*`/`secrets/`, `server.pid`/`*.pid`, `*.log`, `.pytest_cache/`, and editor/OS artifacts.
- Validated inside the running container (`docker compose up`): `/health`, `/scrape/quotes?pages=1` (confirms Playwright/Chromium actually launches inside the container, not just installs), `POST /cache/clear`, and structured JSON logging all behave identically to the non-Docker run.
- Validated per-IP rate limiting (P4-4) survives containerization: 110 requests to `/scrape/quotes?pages=1` returned 100x `200` and 10x `429`, matching the documented 100 req/min limit.

### In Phase 4 commit (P4-6, in progress)
- Added `cache_backends/` package with async `CacheBackend` interface (`get`, `set`, `clear`)
  and `TTLCacheBackend` adapter, faithfully wrapping the existing root `cache.py` TTLCache
  logic (same in-memory dict + TTL expiry semantics), storing native Python objects (not
  strings). Verified via behavioral script (not just import): __init__ runs correctly,
  set/get roundtrip with a dict, TTL expiry deletes and returns None, clear() empties store.
  Root `cache.py` and `main.py` remain untouched -- not yet wired in.
- Added `redis>=5.0.0` to `requirements.txt` (redis-py, includes `redis.asyncio`).
- Next: implement `RedisCacheBackend` in `cache_backends/` with JSON serialization
  (`model_dump(mode="json")` for datetime fields) and `scraper:` key prefixing.
  

### In Phase 4 commit (P4-6, in progress, continued)
- Added `RedisCacheBackend` in `cache_backends/redis_backend.py`, implementing `CacheBackend`
  via `redis.asyncio`. Applies a `scraper:` key prefix on all reads/writes/clears (prevents
  collisions if Redis is ever shared with another service). Serializes values to JSON with a
  datetime-to-ISO fallback (callers pass raw dicts, some containing `datetime` fields, without
  needing to pre-convert them). Uses Redis-native `EX` for TTL (no manual expiry logic).
  `clear()` uses `SCAN` + `DEL` scoped to the `scraper:` prefix -- never `FLUSHALL`/`FLUSHDB`.
- Added `redis` service (`redis:7-alpine`) to `docker-compose.yml`, with a named volume
  (`redis_data`) for persistence. Not yet wired to the `web` service (no `depends_on`, `web`
  does not read `REDIS_URL` yet).
- Verified `RedisCacheBackend` against a live Redis container (not just imports): set/get
  roundtrip with a native dict, TTL expiry via native Redis `EX`, and `clear()` scoped
  correctly -- confirmed independently via `redis-cli KEYS "scraper:*"` returning empty after
  `clear()`. `redis>=5.0.0` (installed: 8.1.0) confirmed present in the local venv.
- Root `cache.py` and `main.py` remain untouched -- not yet wired in.
- Next: implement backend factory (`REDIS_URL` env var present -> Redis; absent -> TTLCache)
  with a startup `PING` check (fail-hard if `REDIS_URL` is set but Redis is unreachable at
  boot), then wire main.py's endpoints to use the injected backend instead of the direct
  `cache` import.

### In Phase 4 commit (P4-6, completed)
- Wired the cache backend abstraction into `main.py`: added `cache_backends/factory.py` with
  `get_cache_backend()` (REDIS_URL present -> RedisCacheBackend, absent -> TTLCacheBackend)
  and `verify_backend()` (PING check for Redis, no-op for TTLCache). Backend is instantiated
  once at startup via FastAPI's `lifespan` context manager and stored in `app.state.cache`.
  All three endpoints (`/scrape/quotes`, `/scrape/prices`, `POST /cache/clear`) now use
  `request.app.state.cache` with `await`, instead of importing the root `cache.py` singleton
  directly. Root `cache.py` is no longer imported anywhere but was intentionally left in place
  (not deleted -- that's a separate future decision, not part of P4-6 scope).
- Fail-hard behavior validated with real evidence across 3 scenarios:
  (1) REDIS_URL unset -> TTLCache fallback, all endpoints behave identically to pre-P4-6.
  (2) REDIS_URL set + Redis reachable -> RedisCacheBackend selected and PING-verified at
      startup, confirmed both via structured logs and independently via `redis-cli KEYS
      "scraper:*"` after hitting `/scrape/quotes`.
  (3) REDIS_URL set + Redis unreachable (container stopped) -> app raises
      `redis.exceptions.ConnectionError` during the `lifespan` startup check and exits
      without reaching `Application startup complete` -- confirmed the app never binds to the
      port in this state (no silent degraded startup).
- Added unit test coverage: `tests/test_ttl_cache_backend.py`, `tests/test_redis_cache_backend.py`,
  `tests/test_cache_factory.py` (23 total tests across the full suite, 0 failures). Redis tests
  mock `redis.asyncio` entirely (patched at `cache_backends.redis_backend.redis.from_url`) --
  no live Redis server or `fakeredis` dependency required for the test suite to run,
  consistent with existing scraper test conventions (mocked Playwright pages).
- P4-6 is now fully complete: cache persistence is optional (feature-flagged via `REDIS_URL`),
  falls back safely to the existing in-memory TTLCache, and fails loudly (not silently) if
  Redis is explicitly configured but unreachable at startup.

## Bugs known -- status

### B1 -- Mojibake in `/scrape/quotes` output -- RESOLVED
- **Root cause (confirmed with forensic evidence):** the client's HTTP library decoded HTTP
  bodies as ISO-8859-1 when the `Content-Type` header lacked a `charset`. FastAPI's default
  was `application/json` without charset.
- **Evidence:** UTF-8 bytes for an accented character, decoded as UTF-8, produced correct
  text; the same bytes decoded as ISO-8859-1 produced mojibake. A byte-accurate tool
  (`curl.exe`) showed correct output; the client tool that lacked charset awareness showed
  mojibake. Confirmed 100% client-side.
- **Fix:** `Utf8CharsetMiddleware` in `main.py` adds `charset=utf-8` to all JSON responses.
- **Validated:** 3-layer check passed (py_compile + import + endpoint tests, no regression).

### B2 -- `base_scraper.py:__aexit__` not protected against cleanup failures -- RESOLVED
- **Fixed:** wrapped each cleanup step in try/except in `scrapers/base_scraper.py`.
- **Impact:** prevents orphan browser processes if `_browser.close()` raises.

### B3 -- User-Agent truncated in `base_scraper.py` -- RESOLVED
- **Fixed:** replaced the truncated UA with a full, current browser UA string.
- **Note:** functional impact (better scraping success on anti-bot sites) cannot be
  validated without real target URLs.

### B4 -- `JobOffer` class in `models.py` was dead code -- RESOLVED
- Removed the class. No imports or usages anywhere.

### B5 -- README drift (documented features that did not exist in code) -- RESOLVED
- **Fixed:** rewrote `README.md` to match actual code and the actual install/run command.

### B6 -- `requirements.txt` had unused dependencies -- RESOLVED
- Removed dependencies that were installed but never imported.

### B7 -- No `.gitignore` -- RESOLVED
- Added, covering local agent session state and one-off scripts.

### B8 -- No `/cache/clear` endpoint -- RESOLVED
- **Fixed:** implemented in P4-2 (`POST /cache/clear`). This entry and the Endpoints
  table above had gone stale after that commit shipped -- corrected here.

### B9 -- `SESSION_STATE.md` UTF-8 corruption -- RESOLVED
- **Root cause:** an automated edit corrupted UTF-8 encoding while editing this file.
- **Evidence:** byte-level mojibake patterns found via a byte scan.
- **Fix:** rewrote this file in ASCII-only content.
- **Lesson:** restrict tracked docs to ASCII-safe content when an agent will edit them, and
  verify byte-level encoding on `git diff` after automated edits to `.md` files.

## Workflow discipline rules (formalized in `CLAUDE.md` + `AGENTS.md`)

1. **Evidence before hypothesis:** state which command will verify a hypothesis before
   proposing a fix. If a hypothesis fails twice, it is forbidden to propose it again without
   new evidence.
2. **Two-shell reality:** the user's terminal is PowerShell 5.1; the agent's Bash tool is Git
   Bash. Use bash natively for `cat`/`grep`/`sed`; wrap in `powershell -Command` only for
   Windows cmdlets. Use `taskkill //PID` not `kill`.
3. **Encoding verification:** to inspect JSON endpoint output for encoding diagnosis, use
   `curl.exe` (NOT `Invoke-WebRequest`).
4. **3-layer validation:** (1) `python -m py_compile <files>` (2) `python -c "import main"`
   (3) `curl.exe http://localhost:8000/...`. Do not mix layers.
5. **One change per commit.** Never combine unrelated fixes in a single commit.
6. **Dependency removal needs 3 checks** before removing any dep from `requirements.txt`
   (see `CLAUDE.md`).
7. **Update this file after every commit.** State changes must be reflected here before the
   session ends.
8. **Automated edits can corrupt UTF-8 in markdown files.** Run a byte-level check on
   `git diff` (not the whole file) after any automated edit to a `.md` file with non-ASCII
   content. Prefer ASCII-only content in tracked docs.

## Phase progress

- [x] **Phase 0 -- Recovery and git init**
- [x] **Phase 1 -- Encoding root cause confirmed and fixed (B1)**
- [x] **Phase 2 -- Workflow discipline formalized in `CLAUDE.md`/`AGENTS.md`**
- [x] **Phase 3 -- Stabilization** (dead code, dependency cleanup, User-Agent fix, cleanup hardening, README alignment -- all committed individually)
- [x] **Baseline tagged as stable release** (`v1.0-baseline`)
- [x] **Phase 4 -- Hardening and roadmap items.** P4-1 (tests), P4-2 (`/cache/clear`), P4-3 (structured logging), P4-4 (rate limiting), P4-5 (Docker), and P4-6 (Redis cache backend, feature-flagged) are all done and validated. See `ROADMAP.md` for the full scoped list. Nothing in `ROADMAP.md` should be described in `README.md` as already implemented until it is merged and validated -- this is the rule that prevents repeating B5.
- [ ] **Future -- Scope expansion.** Items in `ROADMAP.md` under "Future" are explicitly not prioritized; they are backlog only.

## Lessons learned (do NOT repeat)

1. A parsing library can silently ignore an explicit encoding parameter when given
   already-decoded text. Verify library behavior before relying on an encoding parameter.
2. A client-side HTTP tool can misdecode a response body if the server does not declare
   `charset` explicitly, even when the server bytes are correct. Always verify with a
   byte-accurate tool (`curl.exe`) before assuming a server bug. (B1 root cause -- confirmed
   with byte-level forensic evidence.)
3. `uvicorn` is NOT in PATH on this machine. Always use `python -m uvicorn`.
4. In-memory cache only clears on process restart or via an explicit `cache.clear()` call
   from Python. No HTTP endpoint yet.
5. Do NOT propose encoding fixes in `quotes_scraper.py` without new byte-level evidence --
   B1 was a client bug, not a server bug. The scraper code was always correct.
6. Before proposing any fix, run a diagnostic that produces byte-level evidence. A
   hypothesis without evidence guarantees a debugging loop.
7. A text search for `import <pkg>` is NOT sufficient to declare a dependency unused. A
   package can be a CLI tool invoked via `python -m <pkg>` without ever being imported.
   Check all 3 conditions in `CLAUDE.md`'s "Dependency removal" section before removing any
   dependency. (Caught during dependency cleanup review -- `uvicorn` was almost removed by
   mistake.)
8. The agent's Bash tool uses Git Bash, not PowerShell. Use `cat`/`grep`/`sed` natively. Use
   `taskkill //PID <pid> //F` for Windows processes, not `kill <pid>`.
9. Before appending content to a file, verify whether the content already exists. Avoids
   silent duplicates that confuse `git diff` later.
10. Automated edits can corrupt UTF-8 encoding when editing `.md` files with non-ASCII
    characters. After any automated edit to a `.md` file, run a byte-level check on the diff.
    Prefer ASCII-only content in project docs that an agent will edit.
11. An agent's verbal report of a command's output may be a summary or reconstruction, not
    the real bytes. For regression validation (especially encoding), always capture raw
    output directly.
12. Byte-pattern checks for corruption have false positives when a file intentionally
    contains mojibake-like strings (e.g., a bug report showing the corrupted string as
    evidence). Apply the check to `git diff` output, not to the whole file.
13. `python -m py_compile` with no file arguments only prints a usage message. It does not
    compile a directory by default -- always pass the explicit file list.
14. **PowerShell's `$ErrorActionPreference = "Stop"` can escalate benign native command warnings into terminating errors.** On Windows repos with `core.autocrlf` enabled, `git diff` routinely writes "LF will be replaced by CRLF" warnings to stderr. If that stderr is captured via `2>&1` while `$ErrorActionPreference` is "Stop", PowerShell crashes the script before running real logic. Real failures should be detected via `$LASTEXITCODE`, not by escalating stderr to exceptions. (Caught during `scan-markdown.ps1` debugging -- the hook crashed on every `.md` edit due to a Git autocrlf warning, not a real bug.)
15. Closing a roadmap item in commits does not guarantee every reference to it elsewhere in this file gets updated -- the Endpoints table and B8 stayed stale after P4-2 shipped `/cache/clear`. When closing an item, grep this file for every place that feature is mentioned, not just the commit-history section.
16. **`unittest.mock.AsyncMock` cannot correctly simulate a method that returns an async
    generator (e.g. `redis.asyncio`'s `scan_iter()`).** Calling an `AsyncMock` returns a
    coroutine, but `async for` requires an object with `__aiter__`. Fix: assign a plain
    `Mock(side_effect=<async generator function>)` instead, so the call is synchronous and
    returns the async generator directly, while still supporting call-assertion methods like
    `assert_called_once_with`. (Caught while writing `tests/test_redis_cache_backend.py` --
    initial `AsyncMock` usage raised `TypeError: 'async for' requires an object with __aiter__
    method, got coroutine`.)