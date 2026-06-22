# SESSION_STATE.md

> Single source of truth for project state. Any new Claude Code session MUST read this file first.

**Last updated:** 2026-06-21
**Phase:** 3 (EstabilizaciÃ³n) â€” B4 âœ“, B6 âœ“, B3 âœ“, B2/B5 pending

---

## Project snapshot

- **Type:** FastAPI REST scraping API (real-time)
- **Stack:** FastAPI + Playwright + BeautifulSoup4 + Pydantic v2 + uvicorn + in-memory TTLCache
- **Python:** 3.14.5
- **OS:** Windows 10 + PowerShell 5.1 (NOT PowerShell 7+). Claude Code's Bash tool uses Git Bash.
- **Working dir:** `C:\Users\Generation\Desktop\proyecto2_scraper_api`
- **Server command:** `python -m uvicorn main:app --host 0.0.0.0 --port 8000`
  - Note: `uvicorn` is NOT in PATH. Must use `python -m uvicorn`.
- **Console code page:** 65001 (UTF-8) â€” confirmed via `chcp`

## Model routing (Claude Code via free-claude-code-live proxy @ port 8083)

| Slot              | Model                                         |
|-------------------|-----------------------------------------------|
| `opus` (main)     | `minimaxai/minimax-m2.7`                      |
| `sonnet`          | `nvidia_nim/nvidia/nemotron-3-super-120b-a12b` |
| `haiku`           | `nvidia_nim/nvidia/nemotron-3-super-120b-a12b` |
| `subagent`        | `nvidia_nim/nvidia/nemotron-3-super-120b-a12b` |

**Launch scripts:**
- Proxy: `start-freecc-proxy.ps1` (port 8083)
- Project session: `start-freecc-project-experimental.ps1 -ProjectPath <path>` â€” boots `claude --model opus` (Minimax M2.7)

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

### In Fase 2 commits `f939322`, `158c149`, `97d73b5`
- `CLAUDE.md`: rewritten with concrete environment rules, model routing, two-strike rule, 3-layer validation, lessons learned.
- `AGENTS.md`: rewritten with operating charter, two-strike rule for hypotheses, concrete validation baseline, lessons learned.

### In Fase 3 commits `9c92f34`, `5a3f0fe` (B4)
- `models.py`: removed dead `JobOffer` class (defined but never imported or used).

### In Fase 3 commits `0af3384`, `a67fa72` (B6)
- `requirements.txt`: removed `httpx`, `apscheduler`, `python-dotenv` (installed but never imported).

### In Fase 2 revision (this commit batch)
- `CLAUDE.md`: corrected "Environment hard rules" to reflect that Claude Code uses Git Bash, not PowerShell. Added new section "Dependency removal â€” special rule" with 3 checks before removing any dep. Added lessons learned #7 and #8.
- `.gitignore`: added `.claude/` to ignore Claude Code session state directory.

## Bugs known â€” status

### B1 â€” Mojibake "AndrÃƒÂ© Gide" â€” âœ… RESOLVED (commit `7752b6d`)
- **Root cause (confirmed with forensic evidence):** PowerShell 5.1's `Invoke-WebRequest` decodes HTTP bodies as ISO-8859-1 when `Content-Type` header lacks `charset`. FastAPI default was `application/json` without charset.
- **Evidence:** Bytes `C3 A9` (UTF-8 for `Ã©`) decoded as UTF-8 â†’ `AndrÃ© Gide`; same bytes decoded as ISO-8859-1 â†’ `AndrÃƒÂ© Gide`. `curl.exe` showed correct output; `Invoke-WebRequest` showed mojibake. Confirmed 100% client-side bug.
- **Fix:** `Utf8CharsetMiddleware` in `main.py` adds `charset=utf-8` to all JSON responses.
- **Validated:** 3-layer check passed (py_compile + import + endpoint tests, no regression).

### B2 â€” `base_scraper.py:__aexit__` not protected against cleanup failures â€” OPEN
- If `self._browser.close()` raises, `self._playwright.stop()` is skipped â†’ orphan playwright processes.
- Fix: wrap each cleanup step in try/except.

### B3 â€” User-Agent truncated in `base_scraper.py` â€” âœ… RESOLVED (commit `023153c`)
- **Fixed:** Replaced truncated UA with full Chrome 130 UA string in `scrapers/base_scraper.py` line 31.
- **Impact:** Anti-bot sites should no longer reject the request due to bot-like UA.

### B4 â€” `JobOffer` class in `models.py` is dead code â€” âœ… RESOLVED (commit `9c92f34`)
- Removed the class. No imports or usages anywhere.

### B5 â€” README drift (4 lies + 1 wrong command) â€” OPEN
- Mentions `/scrape/jobs` endpoint â†’ does not exist
- Mentions `jobs_scraper.py` file â†’ does not exist
- Mentions `config.py` â†’ does not exist
- Mentions `apscheduler` for cache â†’ false, cache is `TTLCache` in memory
- Install command `python main.py` â†’ `python -m uvicorn main:app` works better

### B6 â€” `requirements.txt` has 3 unused dependencies â€” âœ… RESOLVED (commit `0af3384`)
- Removed `httpx`, `apscheduler`, `python-dotenv` (never imported).
- `requirements.txt` now has 5 deps: fastapi, uvicorn[standard], playwright, beautifulsoup4, pydantic.

### B7 â€” No `.gitignore` â€” âœ… RESOLVED (commit `2763f9a`)
- Updated in Fase 2 revision to also ignore `.claude/` (Claude Code session state).

### B8 â€” No `/cache/clear` endpoint â€” OPEN (Fase 4 candidate)
- `TTLCache.clear()` exists but cannot be invoked via HTTP.

## Workflow discipline rules (formalized in CLAUDE.md + AGENTS.md â€” Fase 2)

1. **Evidence before hypothesis:** Before proposing a fix, indicate which command will verify the hypothesis. If a hypothesis fails 2 times, it is FORBIDDEN to propose it again without new evidence.
2. **Two-shell reality:** User's terminal is PowerShell 5.1. Claude Code's Bash tool is Git Bash. Use bash natively for `cat`/`grep`/`sed`; wrap in `powershell -Command` only for Windows cmdlets. Use `taskkill //PID` not `kill`.
3. **Encoding verification:** To inspect JSON endpoint output for encoding diagnosis, use `curl.exe` (NOT `Invoke-WebRequest`).
4. **3-layer validation:** (1) `python -m py_compile <files>` (2) `python -c "import main"` (3) `curl.exe http://localhost:8000/...`. Do not mix layers.
5. **One change per commit:** Never combine unrelated fixes in a single commit.
6. **Dependency removal needs 3 checks:** Before removing any dep from `requirements.txt`, verify it is NOT (a) a CLI tool invoked via `python -m <pkg>`, (b) a transitive dep needed at runtime, (c) a plugin/loader. `Select-String 'import <pkg>'` is NOT sufficient.
7. **Update this file after every commit:** State changes must be reflected here before the session ends.

## Model delegation protocol (formalized in CLAUDE.md + AGENTS.md â€” Fase 2)

| Task type                                                | Model    | How to invoke                  |
|----------------------------------------------------------|----------|--------------------------------|
| Plan, root-cause analysis, prompt design, architecture   | Minimax  | Session main (already `opus`)  |
| Code edit with well-defined diff                         | Nemotron | `Task` tool with subagent      |
| Mechanical validation (py_compile, file reads, format)   | Nemotron | `Task` tool with subagent      |
| Codebase exploration                                     | Nemotron | `Task` tool with `Explore`     |

## Phase progress

- [x] **Fase 0 â€” Recovery + git init** (commits `1b973e6`, `2763f9a`)
- [x] **Fase 1 â€” Confirm mojibake root cause + fix** (commits `7752b6d`, `18b877c`)
  - [x] 4 diagnostic tests run, hypothesis confirmed at 100%
  - [x] `Utf8CharsetMiddleware` added to `main.py`
  - [x] 3-layer validation passed
- [x] **Fase 2 â€” Workflow discipline** (commits `f939322`, `158c149`, `97d73b5`)
  - [x] `CLAUDE.md` rewritten
  - [x] `AGENTS.md` rewritten
  - [x] Fase 2 revision: CLAUDE.md corrected for Git Bash reality + new lessons learned #7, #8
- [ ] **Fase 3 â€” EstabilizaciÃ³n** (5 single-file commits)
  - [x] B4: `JobOffer` dead code removal (commits `9c92f34`, `5a3f0fe`)
  - [x] B6: requirements.txt cleanup (commits `0af3384`, `a67fa72`)
  - [x] B3: User-Agent completion
  - [ ] B2: `__aexit__` protection
  - [ ] B5: README alignment
- [ ] **Fase 4 â€” Hardening opcional** (tests, `/cache/clear`, etc.)

## Lessons learned (do NOT repeat)

1. BS4 ignores `from_encoding` when given Unicode markup (it warns and discards the param). Do NOT try this again.
2. `Invoke-WebRequest` on PS 5.1 decodes bodies as ISO-8859-1 if `Content-Type` lacks `charset`. Use `curl.exe` for endpoint validation. **(B1 root cause â€” confirmed with byte-level forensic evidence.)**
3. `uvicorn` is NOT in PATH on this machine. Always use `python -m uvicorn`.
4. In-memory cache (`TTLCache`) only clears on process restart or via `cache.clear()` from Python. No HTTP endpoint yet.
5. Do NOT propose encoding fixes in `quotes_scraper.py` â€” B1 was a client bug, not a server bug. The scraper code was always correct.
6. Before proposing any fix, run a diagnostic that produces byte-level evidence. Hypothesis without evidence = guaranteed loop.
7. `Select-String 'import <pkg>'` is NOT sufficient to declare a dependency unused. `uvicorn` is invoked as `python -m uvicorn`, not imported. Check 3 conditions in CLAUDE.md "Dependency removal" section before removing any dep. **(Caught during B6 review â€” `uvicorn` was almost removed by mistake.)**
8. Claude Code's Bash tool uses Git Bash, not PowerShell. Use `cat`/`grep`/`sed` natively. Use `taskkill //PID <pid> //F` for Windows processes, not `kill <pid>`.