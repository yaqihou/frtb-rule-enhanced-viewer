---
name: Stage 2 Package Skeleton Implementation Record
description: Phase 0 checkpoint for Stage 2 LLM parser package setup, dependencies, decision records, configuration, CLI skeleton, and smoke tests.
id: 20260528-stage-2-package-skeleton-ir
version: 1
status: draft
tags:
  - implementation-record
  - llm
  - google-adk
  - litellm
  - phase-0
context_dependencies:
  - workspace/2026-05-28-C-pure-LLM-powered-parsing-pipeline/IP01-stage-2-llm-parsing-package.md
  - workspace/2026-05-28-C-pure-LLM-powered-parsing-pipeline/DR03-stage-2-llm-parser-architecture.md
  - workspace/2026-05-28-C-pure-LLM-powered-parsing-pipeline/DR04-google-adk-custom-litellm-runtime.md
last_updated: 2026-05-28T15:59:24-04:00
---

# Stage 2 Package Skeleton Implementation Record

## Phase

Phase 0: Records, Dependencies, And Package Skeleton.

## What Was Built

- Added `DR03-stage-2-llm-parser-architecture.md`.
- Added `DR04-google-adk-custom-litellm-runtime.md`.
- Added `.env.example` with Stage 2 LLM settings and no secrets.
- Added dependencies through `uv add`:
  - `google-adk>=1.27.1`
  - `litellm==1.82.2`
  - `python-dotenv>=1.0.0`
- Added `clean-parse-frtb-llm` script entry point.
- Added `src/clean_parse_frtb_llm/` package skeleton:
  - `__init__.py`
  - `config.py`
  - `cli.py`
- Implemented safe config loading with redacted output, validation, and default `FRTB_LLM_CONCURRENCY=1`.
- Added Stage 2 CLI command stubs for the planned command surface.
- Added no-network smoke tests under `tests/llm/`.

## Validation

Commands run:

```text
uv lock --check
uv run ruff check src/clean_parse_frtb_llm tests/llm
uv run pytest tests/llm
uv run pytest
uv run clean-parse-frtb-llm --help
```

Results:

- Lockfile check passed.
- Ruff passed for Stage 2 package and tests.
- Stage 2 smoke tests passed: 6 tests.
- Full test suite passed: 28 tests.
- `uv run clean-parse-frtb-llm --help` displayed the planned command surface.

## Deviations

- `uv add` resolved `google-adk==2.1.0` even though the plan lists `google-adk>=1.27.1`. The lower bound remains flexible in `pyproject.toml`; `DR04` now explicitly requires probing installed ADK 2.1.0 behavior before broad model calls.
- Phase 0 added only config and CLI skeleton modules, not all planned placeholder files. The remaining modules should be added when their phases implement real behavior to avoid empty code files.

## Open Items For Next Phase

- Implement Phase 1 Stage 1 artifact loading.
- Add `inspect-stage1` real behavior.
- Include Article 325 and Article 115 in the prototype candidate-selection logic during the input-builder phase.
- Probe whether ADK `LiteLlm` expects `api_base` or `base_url` with the custom endpoint during Phase 3.

## Phase Gate

Phase 0 acceptance criteria are met. Proceed to Phase 1 only after approval.
