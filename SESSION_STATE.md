# SESSION_STATE.md

> Single source of truth for project state. Any new Claude Code session MUST read this file first.

**Last updated:** 2026-06-21
**Phase:** 2 (Workflow discipline complete) → next: Fase 3 (estabilización)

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

## Endpoints (current, validated)

| Method | Path                          | Status      | Notes                                              |
|--------|-------------------------------|-------------|----------------------------------------------------|
| GET    | `/`                           | working     | Returns name, version, endpoints list              |
| GET    | `/health`                     | working     | `{"status":"healthy","timestamp":"..."}`           |
| GET    | `/scrape/quotes?pages=N`      | working     | `1 <= N <= 5`, scrapes quotes.toscrape.com         |
| GET    | `/scrape/prices?url=...`      | working     | Basic URL validation; `price` may be null          |

## Fixes applied

### In baseline commit `1b973e6` (from previous thread)
- `models.py`: `Quote.tags` uses `Field(default_factory=list)`
- `models.py`: `PriceResult.scraped_at` and `APIResponse.scraped_at` use `Field(default_factory=datetime.now)`
- `main.py`: both scraper endpoints wrap calls in `try/except` + `HTTPException(500)`
- `main.py`: both endpoints use `error_msg = str(e) or "unknown error"`
- `main.py`: `/scrape/prices` validates URL starts with `http://` or `https://`
- `main.py`: `/scrape/quotes` enforces `1 <= pages <= 5`

### In Fase 1 commit `7752b6d` (this session)
- `main.py`: added `Utf8CharsetMiddleware` that forces `Content-Type: application/json; charset=utf-8` on all JSON responses. Resolves B1 (mojibake was a client-side bug in PS 5.1, not a server bug).

### In Fase 2 commits (this session)
- `CLAUDE.md`: rewritten with concrete environment rules, model routing, two-strike rule, 3-layer validation, lessons learned.
- `AGENTS.md`: rewritten with operating charter, two-strike rule for hypotheses, concrete validation baseline, lessons learned.

## Bugs known — status

### B1 — Mojibake "AndrÃ© Gide" — ✅ RESOLVED (commit `7752b6d`)
- **Root cause (confirmed with forensic evidence):** PowerShell 5.1's `Invoke-WebRequest` decodes HTTP bodies as ISO-8859-1 when `Content-Type` header lacks `charset`. FastAPI default was `application/json` without charset.
- **Evidence:** Bytes `C3 A9` (UTF-8 for `é`) decoded as UTF-8 → `André Gide`; same bytes decoded as ISO-8859-1 → `AndrÃ© Gide`. `curl.exe` showed correct output; `Invoke-WebRequest` showed mojibake. Confirmed 100% client-side bug.
- **Fix:** `Utf8CharsetMiddleware` in `main.py` adds `charset=utf-8` to all JSON responses.
- **Validated:** 3-layer check passed (py_compile + import + endpoint tests, no regression).

### B2 — `base_scraper.py:__aexit__` not protected against cleanup failures — OPEN
- If `self._browser.close()` raises, `self._playwright.stop()` is skipped → orphan playwright processes.
- Fix: wrap each cleanup step in try/except.

### B3 — User-Agent truncated in `base_scraper.py` — OPEN
- Current: `"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"`
- Missing: `(KHTML, like Gecko) Chrome/... Safari/537.36`
- Impact: Anti-bot sites may reject → `price: null`.

### B4 — `JobOffer` class in `models.py` is dead code — ✅ RESOLVED (commit `9c92f34`)
- Defined but never imported or used anywhere.

### B5 — README drift (4 lies + 1 wrong command) — OPEN
- Mentions `/scrape/jobs` endpoint → does not exist
- Mentions `jobs_scraper.py` file → does not exist
- Mentions `config.py` → does not exist
- Mentions `apscheduler` for cache → false, cache is `TTLCache` in memory
- Install command `python main.py` → `python -m uvicorn main:app` works better

### B6 — `requirements.txt` has 3 unused dependencies — ✅ RESOLVED (commit `0af3384`)
- `httpx`, `apscheduler`, `python-dotenv` — installed but never imported.

### B7 — No `.gitignore` — ✅ RESOLVED (commit `2763f9a`)

### B8 — No `/cache/clear` endpoint — OPEN (Fase 4 candidate)
- `TTLCache.clear()` exists but cannot be invoked via HTTP.

## Workflow discipline rules (formalized in CLAUDE.md + AGENTS.md — Fase 2)

1. **Evidence before hypothesis:** Before proposing a fix, indicate which command will verify the hypothesis. If a hypothesis fails 2 times, it is FORBIDDEN to propose it again without new evidence.
2. **PowerShell 5.1 hard rules:** All validation commands must be PS 5.1 valid. No Bash, no `find`, no `cat`. Use `Get-Content`, `Select-String`, or `curl.exe`.
3. **Encoding verification:** To inspect JSON endpoint output, use `curl.exe` (NOT `Invoke-WebRequest`) to avoid PS 5.1's ISO-8859-1 default decoding bug.
4. **3-layer validation:** (1) `python -m py_compile <files>` (2) `python -c "import main"` (3) `curl.exe http://localhost:8000/...`. Do not mix layers.
5. **One change per commit:** Never combine unrelated fixes in a single commit.
6. **Update this file after every commit:** State changes must be reflected here before the session ends.

## Model delegation protocol (formalized in CLAUDE.md + AGENTS.md — Fase 2)

| Task type                                                | Model    | How to invoke                  |
|----------------------------------------------------------|----------|--------------------------------|
| Plan, root-cause analysis, prompt design, architecture   | Minimax  | Session main (already `opus`)  |
| Code edit with well-defined diff                         | Nemotron | `Task` tool with subagent      |
| Mechanical validation (py_compile, file reads, format)   | Nemotron | `Task` tool with subagent      |
| Codebase exploration                                     | Nemotron | `Task` tool with `Explore`     |

## Phase progress

- [x] **Fase 0 — Recovery + git init** (commits `1b973e6`, `2763f9a`)
- [x] **Fase 1 — Confirm mojibake root cause + fix** (commits `7752b6d`, `18b877c`)
  - [x] 4 diagnostic tests run, hypothesis confirmed at 100%
  - [x] `Utf8CharsetMiddleware` added to `main.py`
  - [x] 3-layer validation passed
- [x] **Fase 2 — Workflow discipline** (commits pending)
  - [x] `CLAUDE.md` rewritten
  - [x] `AGENTS.md` rewritten
  - [ ] commit `docs: rewrite CLAUDE.md with workflow discipline rules`
  - [ ] commit `docs: rewrite AGENTS.md with operating charter and lessons learned`
  - [ ] commit `docs: mark Fase 2 complete in SESSION_STATE.md`
- [ ] **Fase 3 — Estabilización** (5 single-file commits)
  - [ ] B5: README alignment
  - [x] B6: requirements.txt cleanup
  - [ ] B2: `__aexit__` protection
  - [ ] B3: User-Agent completion
  - [ ] B4: `JobOffer` dead code removal
- [ ] **Fase 4 — Hardening opcional** (tests, `/cache/clear`, etc.)

## Lessons learned (do NOT repeat)

- BS4 ignores `from_encoding` when given Unicode markup (it warns and discards the param). Do NOT try this again.
- `Invoke-WebRequest` on PS 5.1 decodes bodies as ISO-8859-1 if `Content-Type` lacks `charset`. Use `curl.exe` for endpoint validation. **(B1 root cause — confirmed with byte-level forensic evidence.)**
- `uvicorn` is NOT in PATH on this machine. Always use `python -m uvicorn`.
- In-memory cache (`TTLCache`) only clears on process restart or via `cache.clear()` from Python. No HTTP endpoint yet.
- Do NOT propose encoding fixes in `quotes_scraper.py` — B1 was a client bug, not a server bug. The scraper code was always correct.
- Before proposing any fix, run a diagnostic that produces byte-level evidence. Hypothesis without evidence = guaranteed loop.
