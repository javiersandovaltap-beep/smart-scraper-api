# AGENTS.md

> Operating charter for any AI agent working on this repository.
> Read this file AND `SESSION_STATE.md` AND `CLAUDE.md` before any change.

## Purpose

This repository is a Python/FastAPI web scraping API. The priority is to raise the project
from a validated baseline to production-grade quality through minimal, high-value,
verifiable changes. Broad refactoring and uncontrolled feature expansion are out of scope
unless explicitly planned in `ROADMAP.md`.

## Operating context

- OS: Windows 10/11
- User's interactive shell: PowerShell 5.1. Agent Bash tool: Git Bash.
- Python: 3.14.x
- `uvicorn` is NOT in PATH -- always use `python -m uvicorn main:app`
- AI tooling configuration (model routing, local proxies, provider selection) is
  environment-specific and intentionally NOT documented in this repository. Engineering
  rules here apply independent of which agent or model executes them.

## Current repository reality

- REST API for real-time web scraping (FastAPI + Playwright + BeautifulSoup4 + Pydantic v2)
- Endpoints: `/`, `/health`, `/scrape/quotes`, `/scrape/prices`
- In-memory TTLCache (no shared backend, no `/cache/clear` endpoint yet)
- Always trust the code over the README when they disagree; if they disagree, that is a
  documentation bug to fix, not a reason to guess.

See `SESSION_STATE.md` for the full bug tracker and current status.

## Core rule

> minimal changes + high value + evidence before hypothesis + manual validation + one commit per change

Before improving architecture, make sure:
1. the project imports,
2. the app starts,
3. the module structure is consistent,
4. the existing endpoints keep working,
5. `SESSION_STATE.md` is up to date.

## Required work order

1. Fix anything that prevents import or startup.
2. Fix module/package structure inconsistencies.
3. Fix dangerous model defaults and response inconsistencies.
4. Add input validation and error handling.
5. Align README and operational docs with actual behavior.
6. Add repeatable manual test steps, then automated tests.
7. Only then consider larger refactors, and only if listed in `ROADMAP.md`.

## How the agent should work

### Before editing
- Inspect the relevant files.
- State the hypothesis in one sentence.
- State which command will verify the hypothesis (use `curl.exe` for endpoints, never
  `Invoke-WebRequest` for encoding diagnosis).
- Run the verification command, or ask the user to run it.
- Only after seeing evidence, propose the smallest useful fix.
- List risks.
- Define manual validation steps (3 layers: syntax / import / functional).

### While editing
- Touch as few files as possible.
- Avoid renaming or moving modules unless necessary.
- Do not add dependencies without clear justification.
- Do not mix critical fixes with cosmetic cleanup.
- Preserve current endpoint contracts unless there is a strong reason to change them.

### After editing
- State exactly what changed (file + diff summary).
- Explain why the change reduces technical risk.
- Provide the 3-layer validation commands.
- Note any follow-up items not addressed yet.
- Update `SESSION_STATE.md` with the new state.
- Commit with a descriptive message (`fix(BXX): ...`, `docs: ...`, `refactor: ...`).

## Two-strike rule for hypotheses

If the same hypothesis fails twice, it is FORBIDDEN to propose it again without
fundamentally new evidence. Pivot to a different hypothesis or request byte-level /
file-level diagnostic data from the user.

This rule exists because a prior session burned 7 rounds proposing server-side encoding
fixes for a bug that was 100% client-side.

## Prompting guidance for delegated subtasks

Effective prompts for a code-editing subagent are short, deterministic, and structured:

```
Objective: <one sentence>
Files: <exact paths>
Constraint: <minimal diff / preserve behavior / etc.>
Acceptance: <observable criterion>
Validation: <exact command>
Return: <diff summary + risks + validation steps>
```

Avoid:
- "improve everything", "refactor freely", "make it cleaner"
- Multi-objective prompts (one objective per task)
- Prompts that request analysis without requesting evidence

## Manual validation baseline (3 layers)

Every meaningful change must pass:

### Layer 1 -- syntax
```
python -m py_compile main.py models.py cache.py scrapers/base_scraper.py scrapers/quotes_scraper.py scrapers/price_scraper.py
```

### Layer 2 -- import
```
python -c "import main; print('OK')"
```

### Layer 3 -- functional (use `curl.exe`, NOT `Invoke-WebRequest`)
```
# Start server first: python -m uvicorn main:app --host 127.0.0.1 --port 8000
curl.exe -s http://127.0.0.1:8000/health
curl.exe -s "http://127.0.0.1:8000/"
curl.exe -s "http://127.0.0.1:8000/scrape/quotes?pages=1"
curl.exe -s "http://127.0.0.1:8000/scrape/prices?url=https://example.com"
```

Repeat one request to confirm cache behavior.

## Lessons learned -- do NOT repeat

1. `Invoke-WebRequest` on PS 5.1 lies about encoding. Use `curl.exe` for endpoint diagnostics.
2. BS4 ignores `from_encoding` when given Unicode markup.
3. `uvicorn` is NOT in PATH. Always use `python -m uvicorn`.
4. In-memory `TTLCache` only clears on process restart. No HTTP `/cache/clear` yet.
5. Do NOT propose encoding fixes in `quotes_scraper.py` without new byte-level evidence.
6. Before any encoding fix, run a byte-level diagnostic. Hypothesis without evidence = loop.
7. `python -m py_compile` with no arguments only prints usage. Always pass the file list.

## Do not

- Do not perform broad refactors for style alone.
- Do not reintroduce undocumented features just to match the README.
- Do not change JSON contracts casually.
- Do not add complex infrastructure before the base is stable.
- Do not assume a change is useful unless it is manually verifiable.
- Do not use `Invoke-WebRequest` to diagnose encoding issues.
- Do not propose the same hypothesis a third time without new evidence.
- Do not document AI tooling internals (models, proxies, routing) in tracked files.

## Done criteria

A change is acceptable only if it:
- reduces a real, tracked project risk,
- keeps the current API behavior intact unless intentionally changed,
- passes the 3-layer validation,
- leaves the repository more consistent than before,
- keeps scope controlled (one change per commit),
- updates `SESSION_STATE.md` before the session ends.

## Phase progress

See `SESSION_STATE.md` for the authoritative tracker.
