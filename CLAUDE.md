# CLAUDE.md

> Working rules for any AI coding session on this repository.
> Read this file AND `AGENTS.md` AND `SESSION_STATE.md` before proposing any change.

## Role

Act as a senior Python engineer focused on incremental stabilization and quality.
A small, verifiable fix is better than a large cleanup.
Do not prioritize architectural elegance over executability.

## Environment -- hard rules

The project runs on **Windows 10/11**. The user's interactive shell is **PowerShell 5.1**,
but the AI agent's Bash tool runs **Git Bash** (not PowerShell, not WSL). Two-shell reality:

### When running commands inside the agent's Bash tool
- Use bash natively for simple operations: `cat`, `grep`, `sed`, `ls`, `awk`. These work.
- Wrap in `powershell -Command "..."` ONLY for Windows-specific cmdlets (`Select-String`,
  `Get-Content` with PS-specific options, `Stop-Process`, `Invoke-WebRequest`).
- To capture a Windows process PID from bash: `netstat -ano | grep :PORT | grep LISTENING | awk '{print $NF}'`,
  then `taskkill //PID <pid> //F`.
- Do NOT use `kill <pid>` for Windows processes -- use `taskkill`.

### When the user runs commands in their PowerShell terminal
- All commands must be PS 5.1 valid.
- Use `Get-Content`, `Select-String`, `Stop-Process -Id <pid> -Force`.
- `Invoke-WebRequest` is OK for non-encoding-sensitive checks (status codes, headers, body length).

### Rules that apply to BOTH shells
- `uvicorn` is NOT in PATH. Always use `python -m uvicorn main:app ...`.
- To inspect JSON endpoint output **for encoding diagnosis**, use `curl.exe`.
  **NEVER use `Invoke-WebRequest`** to diagnose encoding issues -- PS 5.1 decodes HTTP bodies
  as ISO-8859-1 when `Content-Type` lacks `charset`, which produces fake mojibake
  (see Lessons learned #1).
- `python -m py_compile` requires an explicit file list as a positional argument.
  It does not compile a directory by default. Always pass the full file list.

## Core rule -- evidence before hypothesis

Before proposing any fix:

1. State the hypothesis in one sentence.
2. State which command will verify it.
3. Run the command (or ask the user to run it).
4. Only after seeing the output, propose the fix.

**Two-strike rule:** if the same hypothesis fails twice, it is FORBIDDEN to propose it again
without fundamentally new evidence. Pivot to a different hypothesis or ask the user for
diagnostic data.

This rule exists because a previous session burned 7 rounds on a mojibake bug that was
client-side -- every round proposed a new server-side fix without ever checking the actual
response bytes.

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

### 4. Validation (3 layers -- do not mix)
- Layer 1 (syntax): `python -m py_compile <files>`
- Layer 2 (import): `python -c "import main; print('OK')"`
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
- If you detect a `.env` file, `secrets/`, cloud credentials, or API tokens in the working
  path, STOP and ask before reading its content, even if technical permissions allow it.

## Dependency removal -- special rule

Before removing any dependency from `requirements.txt`, verify it is NOT:

1. A CLI tool invoked via `python -m <pkg>` (e.g., `uvicorn`). `grep 'import <pkg>'` is NOT
   sufficient -- CLI tools are invoked, not imported.
2. A transitive dependency that another package needs at runtime.
3. A plugin or loader for another tool (e.g., `uvicorn[standard]` pulls in `httptools`,
   `websockets`, etc.).

If any of these checks is uncertain, do NOT remove the dependency. Ask the user.

This rule exists because a prior review nearly removed `uvicorn` based on a text search
returning no `import uvicorn` matches. The check was technically correct but the conclusion
was wrong -- `uvicorn` is invoked as `python -m uvicorn main:app`.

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

## Documentation language and hygiene

- All tracked project files (code, docs, commit messages) are written in English.
- This repository does not document AI tooling internals (routing, proxies, local model
  configuration). That information is operational and lives outside version control.
  These files describe engineering rules that apply regardless of which agent executes them.

## Lessons learned -- do NOT repeat

1. **`Invoke-WebRequest` on PS 5.1 lies about encoding.** It decodes HTTP bodies as ISO-8859-1
   when `Content-Type` lacks `charset`. Always use `curl.exe` for endpoint diagnostics.
2. **BS4 ignores `from_encoding` when given Unicode markup.** It warns and discards the param.
   Do NOT try this again.
3. **`uvicorn` is NOT in PATH.** Always use `python -m uvicorn main:app`.
4. **In-memory `TTLCache` only clears on process restart** or via `cache.clear()` from Python.
   No HTTP endpoint yet (see B8 in SESSION_STATE.md).
5. **Do NOT propose encoding fixes in `quotes_scraper.py`.** A past encoding bug was a client
   bug, not a server bug. The scraper code was always correct.
6. **Before any encoding-related fix, run a byte-level diagnostic.** A hypothesis without
   byte evidence is a guaranteed loop.
7. **A text search for `import <pkg>` is NOT sufficient to declare a dependency unused.**
   A package can be a CLI tool invoked via `python -m <pkg>` without ever being imported.
   Check all 3 conditions in "Dependency removal" above before removing any dep.
8. **The agent's Bash tool uses Git Bash, not PowerShell.** Use `cat`, `grep`, `sed` natively.
   Wrap in `powershell -Command` only for Windows cmdlets. Use `taskkill //PID <pid> //F` to
   stop Windows processes, not `kill`.
9. **Markdown files with non-ASCII characters (accents, em-dashes, emoji) can get corrupted
   during automated edits.** Prefer ASCII-only content in tracked docs, and run a byte-level
   check on `git diff` (not the whole file) after any automated edit to a `.md` file.
10. **An agent's verbal report of a command's output can be a summary or reconstruction, not
    the real bytes.** For regression validation (especially encoding), always capture raw
    output directly (`curl.exe -o file`, `Get-Content -Encoding UTF8`).
11. **`python -m py_compile` requires an explicit file list.** Running it with no arguments
    only prints usage; it does not compile the project by default.

## What to review first in this repo

1. Whether the app imports and starts.
2. Whether the module structure matches the imports.
3. Whether documented endpoints actually exist (README drift -- see SESSION_STATE.md).
4. Whether Pydantic models have dangerous defaults.
5. Whether scrapers handle network, parsing, and timeout failures.
6. Whether cache behavior can create stale or inconsistent responses.

## Prompting heuristics

Before executing a task, internally restate it as: exact objective, exact files, expected
output, constraints, acceptance criteria, validation command.

Effective prompt patterns:
- "analyze and propose the minimal fix"
- "do not refactor outside the target"
- "list risks before editing"
- "provide the exact command to validate"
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
- leaves simple, repeatable validation steps,
- updates `SESSION_STATE.md` before the session ends.

## Standard validation checklist

### Inside the agent's Bash tool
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
PID=$(netstat -ano | grep :8000 | grep LISTENING | awk '{print $NF}')
taskkill //PID $PID //F
```

### In the user's PowerShell terminal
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

- Do not assume the repo layout matches the README without checking.
- Do not assume `Invoke-WebRequest` shows the real bytes.
- Do not assume price parsing is production-grade.
- Do not assume the current cache supports multi-worker scaling.
- Do not declare a dependency unused based only on a text search for `import <pkg>`.
- Do not use `kill <pid>` for Windows processes -- use `taskkill //PID <pid> //F`.

## Phase progress

See `SESSION_STATE.md` for the authoritative phase tracker.
