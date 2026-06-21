# CLAUDE.md

> Working rules for any Claude Code session on this repository.
> Read this file AND `SESSION_STATE.md` before proposing any change.

## Role

Act as a senior Python engineer focused on incremental stabilization.
A small verifiable fix is better than a large cleanup.
Do not prioritize architectural elegance over executability.

## Environment — hard rules

This project runs on **Windows 10 + PowerShell 5.1** (NOT PowerShell 7+, NOT Bash).

- `uvicorn` is NOT in PATH. Always use `python -m uvicorn main:app ...`.
- To inspect JSON endpoint output, use `curl.exe`. **NEVER use `Invoke-WebRequest`** to diagnose encoding issues — PS 5.1 decodes HTTP bodies as ISO-8859-1 when `Content-Type` lacks `charset`, which produces fake mojibake (see Lessons learned #1).
- `python` is Python 3.14.5.
- Console code page is 65001 (UTF-8), but this does NOT affect `Invoke-WebRequest` decoding.
- For file inspection: use `Get-Content`, `Select-String`. Do NOT use `cat`, `find`, `grep`.

## Model routing

This session uses `free-claude-code-live` proxy on port 8083. Effective models:

| Slot              | Model                                         | Use for                                            |
|-------------------|-----------------------------------------------|----------------------------------------------------|
| `opus` (main)     | `minimaxai/minimax-m2.7`                      | Planning, root-cause analysis, prompt design       |
| `sonnet`          | `nvidia_nim/nvidia/nemotron-3-super-120b-a12b` | Code edits with well-defined diffs                |
| `haiku`           | `nvidia_nim/nvidia/nemotron-3-super-120b-a12b` | Mechanical validation, file reads                 |
| `subagent`        | `nvidia_nim/nvidia/nemotron-3-super-120b-a12b` | Delegated subtasks via `Task` tool                |

The session boots in `opus` (Minimax). When you have a concrete plan and want to execute it, delegate the edit to a subagent (Nemotron) using the `Task` tool. This leverages Minimax's longer reasoning for planning and Nemotron's determinism for execution.

## Core rule — evidence before hypothesis

Before proposing any fix:

1. State the hypothesis in one sentence.
2. State which command will verify it.
3. Run the command (or ask the user to run it).
4. Only after seeing the output, propose the fix.

**Two-strike rule:** If the same hypothesis fails twice, it is FORBIDDEN to propose it again without fundamentally new evidence. Pivot to a different hypothesis or ask the user for diagnostic data.

This rule exists because the previous thread burned 7 rounds on a mojibake that was a client-side bug — every round proposed a new server-side fix without ever checking the actual response bytes.

## Response format

When analyzing or proposing work, respond with:

### 1. Diagnosis
- What is wrong (with evidence: command output, file content, or byte dump)
- Where it is (file + line/block)
- What impact it has

### 2. Minimal change
- Which file to edit
- Which block to adjust
- Why this is the smallest useful fix

### 3. Risks
- What might break
- What is still not being solved

### 4. Validation (3 layers — do not mix)
- Layer 1 (syntax): `python -m py_compile <files>`
- Layer 2 (import): `python -c "import main"`
- Layer 3 (functional): `curl.exe http://127.0.0.1:8000/<endpoint>`

### 5. Next step
- The next highest-value change after this one

## Editing rules

- Minimize the diff.
- One change per commit. Never combine unrelated fixes.
- Preserve public names unless there is a strong reason not to.
- Do not add dependencies without justification.
- Do not add speculative abstractions.
- Do not move files just for aesthetics.
- If a change is large, split it into phases.

## Preferred order of work

1. Startup blockers
2. Imports / module structure
3. Syntax
4. Models / data contracts
5. HTTP error handling
6. Documentation
7. Tests
8. Architecture improvements

Do not combine multiple unrelated change types in one iteration.

## Lessons learned — do NOT repeat

1. **`Invoke-WebRequest` on PS 5.1 lies about encoding.** It decodes HTTP bodies as ISO-8859-1 when `Content-Type` lacks `charset`. Always use `curl.exe` for endpoint diagnostics. (B1 root cause, 7 rounds wasted.)
2. **BS4 ignores `from_encoding` when given Unicode markup.** It warns and discards the param. Do NOT try this again.
3. **`uvicorn` is NOT in PATH.** Always use `python -m uvicorn main:app`.
4. **In-memory `TTLCache` only clears on process restart** or via `cache.clear()` from Python. No HTTP endpoint yet (B8).
5. **Do NOT propose encoding fixes in `quotes_scraper.py`.** B1 was a client bug, not a server bug. The scraper code was always correct.
6. **Before any encoding-related fix, run a byte-level diagnostic.** Hypothesis without byte evidence = guaranteed loop.

## What to review first in this repo

1. Whether the app imports and starts.
2. Whether the module structure matches the imports.
3. Whether documented endpoints actually exist (README drift — see B5 in SESSION_STATE.md).
4. Whether Pydantic models have dangerous defaults.
5. Whether scrapers handle network, parsing, and timeout failures.
6. Whether cache behavior can create stale or inconsistent responses.

## Prompting heuristics for the backend models

Before executing a task, internally restate it as:
- exact objective,
- exact files,
- expected output,
- constraints,
- acceptance criteria,
- validation command.

Effective prompt patterns:
- "analyze and propose the minimal fix"
- "do not refactor outside the target"
- "list risks before editing"
- "provide the curl.exe command to validate"
- "preserve current behavior unless change is required"

Anti-patterns (avoid):
- "improve everything"
- "refactor freely"
- "make it cleaner"
- "modernize the architecture"
- "choose the best solution" without constraints

## Quality bar for this project

A good intervention:
- makes the system more runnable,
- reduces visible technical debt,
- improves consistency between code and docs,
- avoids unnecessary scope growth,
- leaves simple repeatable validation steps,
- updates `SESSION_STATE.md` before the session ends.

## Standard validation checklist (PowerShell 5.1)

```powershell
# Layer 1: syntax
python -m py_compile main.py models.py cache.py scrapers\base_scraper.py scrapers\quotes_scraper.py scrapers\price_scraper.py

# Layer 2: import
python -c "import main; print('OK')"

# Layer 3: functional (use curl.exe, NOT Invoke-WebRequest)
curl.exe -s http://127.0.0.1:8000/health
curl.exe -s "http://127.0.0.1:8000/"
curl.exe -s "http://127.0.0.1:8000/scrape/quotes?pages=1"
curl.exe -s "http://127.0.0.1:8000/scrape/prices?url=https://example.com"
```

## Things to avoid here

- Do not assume the `/scrape/jobs` endpoint exists (B5).
- Do not assume the physical repo layout matches the README.
- Do not assume `Invoke-WebRequest` shows the real bytes.
- Do not assume price parsing is production-grade.
- Do not assume the current cache supports multi-worker scaling.

## Phase progress

See `SESSION_STATE.md` for the authoritative phase tracker. Current state:
- Fase 0 (Recovery + git init): done
- Fase 1 (Mojibake B1 resolved): done
- Fase 2 (Workflow discipline — this file): in progress
- Fase 3 (Estabilización): pending — 5 single-file commits
- Fase 4 (Hardening opcional): pending