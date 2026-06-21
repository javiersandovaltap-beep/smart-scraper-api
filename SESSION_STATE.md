# SESSION_STATE.md

> Single source of truth for project state. Any new Claude Code session MUST read this file first.

**Last updated:** 2026-06-21
**Phase:** 0 (Recovery) — in progress

---

## Project snapshot

- **Type:** FastAPI REST scraping API (real-time)
- **Stack:** FastAPI + Playwright + BeautifulSoup4 + Pydantic v2 + uvicorn + in-memory TTLCache
- **Python:** 3.14.5
- **OS:** Windows 10 + PowerShell 5.1 (NOT PowerShell 7+)
- **Working dir:** `C:\Users\Generation\Desktop\proyecto2_scraper_api`
- **Server command:** `python -m uvicorn main:app --host 0.0.0.0 --port 8000`
  - Note: `uvicorn` is NOT in PATH. Must use `python -m uvicorn`.
- **Console code page:** 65001 (UTF-8) — confirmed via `chcp`

## Model routing (Claude Code via free-claude-code-live proxy @ port 8083)

| Slot              | Model                                         |
|-------------------|-----------------------------------------------|
| `opus` (main)     | `minimaxai/minimax-m2.7`                      |
| `sonnet`          | `nvidia_nim/nvidia/nemotron-3-super-120b-a12b` |
| `haiku`           | `nvidia_nim/nvidia/nemotron-3-super-120b-a12b` |
| `subagent`        | `nvidia_nim/nvidia/nemotron-3-super-120b-a12b` |

**Launch scripts:**
- Proxy: `start-freecc-proxy.ps1` (port 8083)
- Project session: `start-freecc-project-experimental.ps1 -ProjectPath <path>` — boots `claude --model opus` (Minimax M2.7)

## Endpoints (current, validated in previous thread)

| Method | Path                          | Status      | Notes                                              |
|--------|-------------------------------|-------------|----------------------------------------------------|
| GET    | `/`                           | working     | Returns name, version, endpoints list              |
| GET    | `/health`                     | working     | `{"status":"healthy","timestamp":"..."}`           |
| GET    | `/scrape/quotes?pages=N`      | working     | `1 <= N <= 5`, scrapes quotes.toscrape.com         |
| GET    | `/scrape/prices?url=...`      | working     | Basic URL validation; `price` may be null          |

## Fixes already applied (present in baseline commit `1b973e6`)

These were applied during the previous thread and remain in the code:

- `models.py`: `Quote.tags` uses `Field(default_factory=list)` (no longer mutable `[]`)
- `models.py`: `PriceResult.scraped_at` uses `Field(default_factory=datetime.now)`
- `models.py`: `APIResponse.scraped_at` uses `Field(default_factory=datetime.now)`
- `main.py`: both scraper endpoints wrap calls in `try/except` + `HTTPException(500)`
- `main.py`: both endpoints use `error_msg = str(e) or "unknown error"` to avoid empty detail
- `main.py`: `/scrape/prices` validates URL starts with `http://` or `https://` (returns 400)
- `main.py`: `/scrape/quotes` enforces `1 <= pages <= 5` via `Query(ge=1, le=5)`

## Bugs known — NOT yet resolved

### B1 — Mojibake "AndrÃ© Gide" in `/scrape/quotes` response
- **Status:** Unconfirmed root cause. 7 rounds in previous thread did NOT resolve.
- **Leading hypothesis (HIGH probability, ~70%):** False positive from PowerShell 5.1's `Invoke-WebRequest`. PS 5.1 (via .NET Framework `HttpWebResponse`) decodes HTTP bodies as ISO-8859-1 when `Content-Type` header lacks `charset`. FastAPI default is `application/json` without charset.
- **Confirmation pending:** Run 4 diagnostic tests (Fase 1) BEFORE any code change.
- **Probable fix (server-side, 1 middleware):** Force `Content-Type: application/json; charset=utf-8` on all JSON responses.
- **All previous attempts already removed from code:** `from_encoding="utf-8"` and `_fix_utf8` helper were tried and rolled back. Current `quotes_scraper.py` has NO encoding fix — clean state.

### B2 — `base_scraper.py:__aexit__` not protected against cleanup failures
- If `self._browser.close()` raises, `self._playwright.stop()` is skipped → orphan playwright processes.
- Fix: wrap each cleanup step in try/except.

### B3 — User-Agent truncated in `base_scraper.py`
- Current: `"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"`
- Missing: `(KHTML, like Gecko) Chrome/... Safari/537.36`
- Impact: Anti-bot sites (MercadoLibre, Amazon, Falabella) may reject → `price: null`.

### B4 — `JobOffer` class in `models.py` is dead code
- Defined but never imported or used anywhere.

### B5 — README drift (4 lies + 1 wrong command)
- Mentions `/scrape/jobs` endpoint → does not exist
- Mentions `jobs_scraper.py` file → does not exist
- Mentions `config.py` → does not exist
- Mentions `apscheduler` for cache → false, cache is `TTLCache` in memory
- Install command `python main.py` → actually `python -m uvicorn main:app` works better

### B6 — `requirements.txt` has 3 unused dependencies
- `httpx`, `apscheduler`, `python-dotenv` — installed but never imported.

### B7 — No `.gitignore` (resolved in this commit)
- Baseline commit `1b973e6` tracked `__pycache__/` and `server.log`. This commit untracks them.

### B8 — No `/cache/clear` endpoint
- `TTLCache.clear()` exists in `cache.py` but cannot be invoked via HTTP.
- Only way to clear cache during dev: restart server.

## Workflow discipline rules (to be enforced in CLAUDE.md update — Fase 2)

These rules address the 5 problems identified in the previous thread:

1. **Evidence before hypothesis:** Before proposing a fix, indicate which command will verify the hypothesis. If a hypothesis fails 2 times, it is FORBIDDEN to propose it again without new evidence.
2. **PowerShell 5.1 hard rules:** All validation commands must be PS 5.1 valid. No Bash, no `find`, no `cat`. Use `Get-Content`, `Select-String`, or `curl.exe`.
3. **Encoding verification:** To inspect JSON endpoint output, use `curl.exe` (NOT `Invoke-WebRequest`) to avoid PS 5.1's ISO-8859-1 default decoding bug when `Content-Type` lacks charset.
4. **3-layer validation:** (1) `python -m py_compile <files>` (2) `python -c "import main"` (3) `curl.exe http://localhost:8000/...`. Do not mix layers in a single check.
5. **One change per commit:** Never combine unrelated fixes in a single commit.
6. **Update this file after every commit:** State changes must be reflected here before the session ends.

## Model delegation protocol (to be formalized in CLAUDE.md — Fase 2)

| Task type                                                | Model    | How to invoke                  |
|----------------------------------------------------------|----------|--------------------------------|
| Plan, root-cause analysis, prompt design, architecture   | Minimax  | Session main (already `opus`)  |
| Code edit with well-defined diff                         | Nemotron | `Task` tool with subagent      |
| Mechanical validation (py_compile, file reads, format)   | Nemotron | `Task` tool with subagent      |
| Codebase exploration                                     | Nemotron | `Task` tool with `Explore`     |

## Phase progress

- [x] **Fase 0 — Recovery + git init**
  - [x] git initialized
  - [x] baseline commit `1b973e6` "baseline: estado actual post-hilo"
  - [ ] `.gitignore` + SESSION_STATE.md commit (in progress — this commit)
- [ ] **Fase 1 — Confirm mojibake root cause** (4 diagnostic tests + 1 minimal fix)
- [ ] **Fase 2 — Workflow discipline** (update CLAUDE.md + AGENTS.md)
- [ ] **Fase 3 — Estabilización** (5 single-file commits: README, requirements, `__aexit__`, UA, `JobOffer`)
- [ ] **Fase 4 — Hardening opcional** (tests, `/cache/clear`, etc.)

## Lessons learned (do NOT repeat)

- BS4 ignores `from_encoding` when given Unicode markup (it warns and discards the param). Do NOT try this again.
- `Invoke-WebRequest` on PS 5.1 decodes bodies as ISO-8859-1 if `Content-Type` lacks `charset`. Use `curl.exe` for endpoint validation.
- `uvicorn` is NOT in PATH on this machine. Always use `python -m uvicorn`.
- In-memory cache (`TTLCache`) only clears on process restart or via `cache.clear()` from Python. No HTTP endpoint yet.
- Do NOT propose encoding fixes in `quotes_scraper.py` until B1 root cause is confirmed via Fase 1 diagnostics.