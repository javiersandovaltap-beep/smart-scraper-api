# CLAUDE.md

## Working mode

Act as a senior Python engineer focused on incremental stabilization.
Do not prioritize architectural elegance over executability.
In this repository, a small verifiable fix is better than a large cleanup.

## Important context

Even though the workflow uses Claude Code, the effective backend model is:

`nvidia_nim/nvidia/nemotron-3-super-120b-a12b`

Because of that, you must behave as follows:
- be explicit,
- avoid hidden assumptions,
- break work into short steps,
- restate constraints,
- produce structured outputs,
- focus on observable results.

## Required response format

When analyzing or proposing work, always respond with this structure:

### 1. Diagnosis
- What is wrong
- Where it is
- What impact it has

### 2. Minimal change
- Which file to edit
- Which block to adjust
- Why this is the smallest useful fix

### 3. Risks
- What might break
- What is still not being solved

### 4. Manual validation
- Commands to run
- Endpoints to test
- Expected result

### 5. Next step
- The next highest-value change after this one

## Main rule

Do not combine multiple unrelated change types in one iteration.

Preferred order:
1. startup,
2. imports,
3. syntax,
4. models,
5. HTTP error handling,
6. documentation,
7. tests,
8. architecture improvements.

## Editing rules

- Minimize the diff
- Preserve public names unless there is a strong reason not to
- Do not add dependencies without justification
- Do not add speculative abstractions
- Do not move files just for aesthetics
- If a change is large, split it into phases

## What to review first in this repo

1. Whether the app imports and starts
2. Whether the module structure matches the imports
3. Whether documented endpoints actually exist
4. Whether Pydantic models have dangerous defaults
5. Whether scrapers handle network, parsing, and timeout failures
6. Whether cache behavior can create stale or inconsistent responses

## Effective prompt heuristics for Nemotron

Before executing a task, internally restate it as:
- exact objective,
- exact files,
- expected output,
- constraints,
- acceptance criteria,
- manual validation.

Use prompts like:
- “analyze and propose the minimal fix”
- “do not refactor outside the target”
- “list risks before editing”
- “provide concrete manual validation steps”
- “preserve current behavior unless change is required”

Avoid prompts like:
- “improve everything”
- “refactor freely”
- “make it cleaner”
- “modernize the architecture”
- “choose the best solution” without constraints

## Quality bar for this project

A good intervention in this repository:
- makes the system more runnable,
- reduces visible technical debt,
- improves consistency between code and docs,
- avoids unnecessary scope growth,
- leaves simple repeatable manual validation steps.

## Standard manual checklist

Use this checklist after any relevant change:

1. `python -m py_compile main.py models.py cache.py`
2. Validate scraper module imports
3. Start the local server
4. Test `GET /health`
5. Test `GET /`
6. Test `GET /scrape/quotes?pages=1`
7. Test `GET /scrape/prices?url=...`
8. Repeat one request to observe cache behavior
9. Confirm README does not contradict actual behavior

## Things to avoid here

- Do not assume the jobs endpoint exists
- Do not assume the physical repo layout matches the README
- Do not assume current timestamps are correct
- Do not assume price parsing is production-grade
- Do not assume the current cache supports multi-worker scaling

## Suggested roadmap

Phase 1:
- make the project importable,
- fix imports and structure,
- fix visible syntax issues.

Phase 2:
- harden models,
- fix defaults,
- add HTTP error handling,
- validate inputs.

Phase 3:
- document manual tests,
- align README,
- document current limitations.

Phase 4:
- add automated tests,
- improve cache and observability,
- evaluate package refactor and additional scrapers.