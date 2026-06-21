# CLAUDE.md

> Working rules for any Claude Code session on this repository.
> Read this file AND `SESSION_STATE.md` before proposing any change.

## Role

Act as a senior Python engineer focused on incremental stabilization.
A small verifiable fix is better than a large cleanup.
Do not prioritize architectural elegance over executability.

## Environment â€” hard rules

The project lives on **Windows 10** with **PowerShell 5.1** as the user's shell, but **Claude Code's Bash tool runs Git Bash** (not PowerShell, not WSL). Two-shell reality:

### When running commands inside Claude Code's Bash tool
- Use bash natively for simple operations: `cat`, `grep`, `sed`, `ls`, `awk`. These work.
- Wrap in `powershell -Command "..."` ONLY for Windows-specific cmdlets (`Select-String`, `Get-Content` with PS-specific options, `Stop-Process`, `Invoke-WebRequest`).
- To capture a Windows process PID from bash: `netstat -ano | grep :PORT | grep LISTENING | awk '{print $NF}'` then `taskkill //PID <pid> //F`.
- Do NOT use `kill <pid>` for Windows processes â€” use `taskkill`.

### When the user runs commands in their PowerShell terminal
- All commands must be PS 5.1 valid.
- Use `Get-Content`, `Select-String`, `Stop-Process -Id <pid> -Force`.
- `Invoke-WebRequest` is OK for non-encoding-sensitive checks (status codes, headers, body length).

### Rules that apply to BOTH shells
- `uvicorn` is NOT in PATH. Always use `python -m uvicorn main:app ...`.
- To inspect JSON endpoint output **for encoding diagnosis**, use `curl.exe`. **NEVER use `Invoke-WebRequest`** to diagnose encoding issues â€” PS 5.1 decodes HTTP bodies as ISO-8859-1 when `Content-Type` lacks `charset`, which produces fake mojibake (see Lessons learned #1).
- `python` is Python 3.14.5.
- Console code page is 65001 (UTF-8), but this does NOT affect `Invoke-WebRequest` decoding.

## Model routing

This session uses `free-claude-code-live` proxy on port 8083. Effective models:

| Slot              | Model                                         | Use for                                            |
|-------------------|-----------------------------------------------|----------------------------------------------------|
| `opus` (main)     | `minimaxai/minimax-m2.7`                      | Planning, root-cause analysis, prompt design       |
| `sonnet`          | `nvidia_nim/nvidia/nemotron-3-super-120b-a12b` | Code edits with well-defined diffs                |
| `haiku`           | `nvidia_nim/nvidia/nemotron-3-super-120b-a12b` | Mechanical validation, file reads                 |
| `subagent`        | `nvidia_nim/nvidia/nemotron-3-super-120b-a12b` | Delegated subtasks via `Task` tool                |

The session boots in `opus` (Minimax). When you have a concrete plan and want to execute it, delegate the edit to a subagent (Nemotron) using the `Task` tool. This leverages Minimax's longer reasoning for planning and Nemotron's determinism for execution.

## Core rule â€” evidence before hypothesis

Before proposing any fix:

1. State the hypothesis in one sentence.
2. State which command will verify it.
3. Run the command (or ask the user to run it).
4. Only after seeing the output, propose the fix.

**Two-strike rule:** If the same hypothesis fails twice, it is FORBIDDEN to propose it again without fundamentally new evidence. Pivot to a different hypothesis or ask the user for diagnostic data.

This rule exists because the previous thread burned 7 rounds on a mojibake that was a client-side bug â€” every round proposed a new server-side fix without ever checking the actual response bytes.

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

### 4. Validation (3 layers â€” do not mix)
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

## Dependency removal â€” special rule

Before removing any dependency from `requirements.txt`, verify it is NOT:

1. A CLI tool invoked via `python -m <pkg>` (e.g., `uvicorn`). `Select-String -Pattern 'import <pkg>'` is NOT sufficient â€” CLI tools are not imported, they are invoked.
2. A transitive dependency that another package needs at runtime.
3. A plugin or loader for another tool (e.g., `uvicorn[standard]` pulls in `httptools`, `websockets`, etc.).

If any of these checks is uncertain, do NOT remove the dependency. Ask the user.

This rule exists because during B6, a subagent proposed removing `uvicorn` based on `Select-String` returning no `import uvicorn` matches. The check was technically correct but the conclusion was wrong â€” uvicorn is invoked as `python -m uvicorn main:app`. The regression was caught in senior review.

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

## Lessons learned â€” do NOT repeat

1. **`Invoke-WebRequest` on PS 5.1 lies about encoding.** It decodes HTTP bodies as ISO-8859-1 when `Content-Type` lacks `charset`. Always use `curl.exe` for endpoint diagnostics. (B1 root cause, 7 rounds wasted.)
2. **BS4 ignores `from_encoding` when given Unicode markup.** It warns and discards the param. Do NOT try this again.
3. **`uvicorn` is NOT in PATH.** Always use `python -m uvicorn main:app`.
4. **In-memory `TTLCache` only clears on process restart** or via `cache.clear()` from Python. No HTTP endpoint yet (B8).
5. **Do NOT propose encoding fixes in `quotes_scraper.py`.** B1 was a client bug, not a server bug. The scraper code was always correct.
6. **Before any encoding-related fix, run a byte-level diagnostic.** Hypothesis without byte evidence = guaranteed loop.
7. **`Select-String 'import <pkg>'` is NOT sufficient to declare a dependency unused.** A package can be a CLI tool invoked via `python -m <pkg>` (e.g., `uvicorn`) without ever being imported. Check all 3 conditions in the "Dependency removal" section above before removing any dep. (Caught during B6 review â€” `uvicorn` was almost removed by mistake.)
8. **Claude Code's Bash tool uses Git Bash, not PowerShell.** Use `cat`, `grep`, `sed` natively. Wrap in `powershell -Command` only for Windows cmdlets. Use `taskkill //PID <pid> //F` to stop Windows processes, not `kill`.

## What to review first in this repo

1. Whether the app imports and starts.
2. Whether the module structure matches the imports.
3. Whether documented endpoints actually exist (README drift â€” see B5 in SESSION_STATE.md).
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

## Standard validation checklist

### Inside Claude Code's Bash tool
```bash
# Layer 1: syntax
python -m py_compile main.py models.py cache.py scrapers/base_scraper.py scrapers/quotes_scraper.py scrapers/price_scraper.py

# Layer 2: import
python -c "import main; print('OK')"

# Layer 3: functional (use curl.exe, NOT Invoke-WebRequest)
python -m uvicorn main:app --host 127.0.0.1 --port 8000 &
SERVER_PID=$!
sleep 2
curl.exe -s http://127.0.0.1:8000/health
curl.exe -s "http://127.0.0.1:8000/scrape/quotes?pages=1"
# Stop server (Windows)
PID=$(netstat -ano | grep :8000 | grep LISTENING | awk '{print $NF}')
taskkill //PID $PID //F
```

### In user's PowerShell terminal
```powershell
# Layer 1
python -m py_compile main.py models.py cache.py scrapers\base_scraper.py scrapers\quotes_scraper.py scrapers\price_scraper.py

# Layer 2
python -c "import main; print('OK')"

# Layer 3
python -m uvicorn main:app --host 127.0.0.1 --port 8000
# (in another terminal)
curl.exe -s http://127.0.0.1:8000/health
curl.exe -s "http://127.0.0.1:8000/scrape/quotes?pages=1"
```

## Things to avoid here

- Do not assume the `/scrape/jobs` endpoint exists (B5).
- Do not assume the physical repo layout matches the README.
- Do not assume `Invoke-WebRequest` shows the real bytes.
- Do not assume price parsing is production-grade.
- Do not assume the current cache supports multi-worker scaling.
- Do not declare a dependency unused based only on `Select-String 'import <pkg>'`.
- Do not use `kill <pid>` for Windows processes â€” use `taskkill //PID <pid> //F`.

## Phase progress

See `SESSION_STATE.md` for the authoritative phase tracker. Current state:
- Fase 0 (Recovery + git init): done
- Fase 1 (Mojibake B1 resolved): done
- Fase 2 (Workflow discipline â€” this file): done, with revision after B6
- Fase 3 (EstabilizaciÃ³n): in progress â€” B4 âœ“, B6 âœ“, B3/B2/B5 pending
- Fase 4 (Hardening opcional): pending