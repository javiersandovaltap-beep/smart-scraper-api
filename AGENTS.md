# AGENTS.md

## Purpose

This repository is a Python/FastAPI scraping API.
The current priority is not broad refactoring or feature expansion.
The priority is to stabilize the project with minimal, high-value changes that can be validated manually without breaking behavior.

## Operating context

- Primary coding workflow: Claude Code
- Operational base: `free-claude-code-live` on port `8083`
- Model backend: NVIDIA NIM
- Effective default model: `nvidia_nim/nvidia/nemotron-3-super-120b-a12b`
- `default`, `opus`, `sonnet`, and `haiku` are mapped to the same stable model
- Do not assume Claude-native behavior; prompts and instructions must be explicit, sequential, and deterministic for Nemotron

## Current repository reality

- This is a REST API for real-time web scraping
- The visible working flows are `quotes` and `prices`
- The codebase shows technical debt in structure, documentation, data modeling, and error handling
- The README does not fully match the current code
- Always trust the code over the documentation when they disagree

## Core rule

Follow this rule at all times:

> minimal changes + high value + manual validation + avoid breakage

Before improving architecture, make sure:
1. the project imports,
2. the app starts,
3. the module structure is consistent,
4. the existing endpoints keep working.

## Required work order

1. Fix anything that prevents import or startup
2. Fix module/package structure inconsistencies
3. Fix dangerous model defaults and response inconsistencies
4. Add input validation and error handling
5. Align README and operational docs with actual behavior
6. Add repeatable manual test steps
7. Only then consider automated tests or larger refactors

## How the agent should work

Before editing:
- inspect the relevant files,
- describe the real problem,
- propose the smallest useful fix,
- list risks,
- define manual validation steps.

While editing:
- touch as few files as possible,
- avoid renaming or moving modules unless necessary,
- do not add dependencies without clear justification,
- do not mix critical fixes with cosmetic cleanup,
- preserve current endpoint contracts unless there is a strong reason to change them.

After editing:
- state exactly what changed,
- explain why the change reduces technical risk,
- provide concrete manual validation steps,
- note any important follow-up items not addressed yet.

## Prompting guidance for Nemotron

Because the real backend is Nemotron rather than Claude:
- use direct instructions,
- ask for numbered plans,
- require explicit constraints,
- prefer deterministic outputs,
- define observable success criteria,
- ask for structured responses.

Recommended prompt structure:
1. objective,
2. context,
3. constraints,
4. files involved,
5. minimal plan,
6. proposed change,
7. manual validation,
8. risks.

## Manual validation baseline

Every meaningful change should try to validate at least:

- Import the app without errors
- Start FastAPI locally
- Check `GET /health`
- Check `GET /`
- Check `GET /scrape/quotes?pages=1`
- Check `GET /scrape/prices?url=...` with a controlled URL
- Confirm cache behavior on a repeated request
- Confirm docs and actual responses still match

## Do not

- Do not perform broad refactors for style alone
- Do not reintroduce undocumented features just to match the README
- Do not change JSON contracts casually
- Do not add complex infrastructure before the base is stable
- Do not assume a change is useful unless it is manually verifiable

## Done criteria

A change is acceptable only if it:
- reduces a real project risk,
- keeps the current API behavior intact unless intentionally changed,
- can be validated manually,
- leaves the repository more consistent than before,
- keeps scope controlled.