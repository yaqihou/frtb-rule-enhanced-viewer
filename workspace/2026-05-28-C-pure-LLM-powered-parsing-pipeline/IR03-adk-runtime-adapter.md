---
name: ADK Runtime Adapter Implementation Record
description: Checkpoint for Stage 2 ADK/LiteLLM adapter, runtime switch, probe command wiring, JSON parsing fallback, and no-network tests.
id: 20260528-stage-2-adk-runtime-adapter-ir
version: 2
status: draft
tags:
  - implementation-record
  - google-adk
  - litellm
  - phase-3
context_dependencies:
  - workspace/2026-05-28-C-pure-LLM-powered-parsing-pipeline/IP01-stage-2-llm-parsing-package.md
  - workspace/2026-05-28-C-pure-LLM-powered-parsing-pipeline/DR04-google-adk-custom-litellm-runtime.md
last_updated: 2026-05-28T00:00:00-04:00
---

# ADK Runtime Adapter Implementation Record

## Phase

Phase 3 partial: ADK/LiteLLM runtime adapter and explicit live probe command wiring.

This checkpoint implements the adapter, no-network tests, and one successful bounded live endpoint probe.

## What Was Built

- Added `FRTB_LLM_RUNTIME=mock|adk`, defaulting to `mock`.
- Updated `.env.example` with `FRTB_LLM_RUNTIME=mock`.
- Extended `LlmSettings` and redacted config output with runtime mode.
- Enforced network command credentials only when runtime is `adk`.
- Added `src/clean_parse_frtb_llm/adk_runtime.py` with:
  - ADK `LiteLlm` model construction.
  - Configurable `api_base` versus `base_url` endpoint parameter.
  - `LlmAgent` construction for bounded-region parsing.
  - `Runner` plus `InMemorySessionService` execution.
  - Final-response event capture from `runner.run_async(...)`.
  - Retry handling for transient timeout/network/rate/server errors.
  - JSON code-fence stripping and embedded JSON object fallback parsing.
  - Pydantic validation into `RegionParsePayload`.
- Updated `run-regions` to dispatch to ADK when `FRTB_LLM_RUNTIME=adk`; otherwise it keeps using the offline mock runner.
- Updated `probe-runtime` to run the first prepared input through ADK and report endpoint/runtime metadata.
- Updated merge logic to read both mock raw payloads and ADK raw response wrappers.
- Added no-network tests for:
  - Plain JSON parsing.
  - Markdown-fenced JSON parsing.
  - Embedded JSON object extraction.
  - Endpoint parameter routing into `LiteLlm`.
  - Runtime credential validation.
- Hardened JSON extraction for noisy model responses that include reasoning before the final JSON payload.
- Added `FRTB_LLM_SKIP_DOTENV=1` test isolation so local `.env` values do not leak into unit tests.

## Validation

Commands run:

```text
uv run ruff check src/clean_parse_frtb_llm tests/llm
uv run pytest tests/llm
uv run ruff check .
uv run pytest
uv run clean-parse-frtb-llm run-all --stage1-output output --llm-output output-llm-prototype --pages prototype --no-resume
FRTB_LLM_RUNTIME=adk FRTB_LLM_MAX_RETRIES=0 FRTB_LLM_TIMEOUT_SECONDS=60 uv run clean-parse-frtb-llm probe-runtime --llm-output output-llm-prototype
```

Results:

- Stage 2 Ruff check passed.
- Stage 2 tests passed: 13 tests.
- Full Ruff check passed.
- Full test suite passed: 35 tests.
- Offline prototype still passes with 2 inputs, 2 responses, 2 candidate nodes, 3 reference candidates, and validation status `pass`.
- Bounded live ADK probe passed using `api_base`, `zai/glm-5.1`, and input `llm-input:article-115:v1`.
- After probe hardening, full test suite passed: 36 tests.

## Deviations

- The adapter currently uses prompt-schema-plus-Pydantic validation, not ADK `output_schema`.
- `run_regions_async` currently awaits records sequentially while respecting the semaphore. This keeps behavior conservative for default concurrency `1`; broader concurrent scheduling should be added after live endpoint limits are known.
- `probe-runtime` requires prepared `llm-inputs.jsonl`; it does not yet synthesize a minimal standalone probe input.
- A default live probe with retries and 120 second timeout exceeded a 180 second shell timeout once. The bounded probe succeeded with `FRTB_LLM_MAX_RETRIES=0` and `FRTB_LLM_TIMEOUT_SECONDS=60`.

## Live Probe Command

After preparing inputs with `build-inputs`, run a bounded live probe with local secrets configured:

```text
FRTB_LLM_RUNTIME=adk FRTB_LLM_MAX_RETRIES=0 FRTB_LLM_TIMEOUT_SECONDS=60 uv run clean-parse-frtb-llm probe-runtime --llm-output output-llm-prototype
```

Verified result: `api_base` works for the configured endpoint. If a future endpoint rejects `api_base`, set:

```text
FRTB_LLM_ENDPOINT_PARAMETER=base_url
```

Then rerun the probe and update `DR04` with the verified parameter.

## Open Items For Next Phase

- Test whether ADK `output_schema` works with the selected endpoint.
- Add run-local raw response directory support if needed.
- Expand runtime error records into `llm-issues.jsonl`.
- Implement broader concurrent scheduling only after endpoint rate limits are measured.
- Run a full Article 115/325 ADK parse through `run-regions`, `merge`, `validate`, and `compare` using bounded runtime settings.

## Phase Gate

Adapter implementation, no-network validation, and bounded live ADK/LiteLLM probe criteria are met. Broader model calls should still use conservative timeout/retry settings until latency is measured.
