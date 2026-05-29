---
name: Google ADK Custom LiteLLM Runtime Decision
description: Decision record for using Google ADK with a customized LiteLLM endpoint in the Stage 2 parser.
id: 20260528-1559-google-adk-custom-litellm-runtime
version: 3
status: draft
tags:
  - decision-record
  - google-adk
  - litellm
  - llm-runtime
context_dependencies:
  - workspace/2026-05-28-C-pure-LLM-powered-parsing-pipeline/planl.md
  - workspace/2026-05-28-C-pure-LLM-powered-parsing-pipeline/IP01-stage-2-llm-parsing-package.md
  - workspace/2026-05-28-C-pure-LLM-powered-parsing-pipeline/references/playground-GoogleADK/
last_updated: 2026-05-28T00:00:00-04:00
---

# Google ADK Custom LiteLLM Runtime Decision

## Context

Stage 2 needs a programmatic LLM runtime that can call a custom endpoint, preserve raw responses, support retries, and eventually support structured output. The playground project demonstrates Google ADK `LlmAgent`, `Runner`, `InMemorySessionService`, and `LiteLlm` with environment-loaded endpoint settings.

Current ADK documentation shows custom endpoint examples using `api_base`, while the playground code uses `base_url`. The installed dependency resolved to Google ADK 2.1.0 and LiteLLM 1.82.2 during Phase 0 setup.

## Decision

Use Google ADK with ADK's `LiteLlm` wrapper for Stage 2 runtime calls, behind a project-local adapter.

The runtime adapter will:

- Construct `LlmAgent` instances for bounded-region parsing.
- Run agents with `Runner` and `InMemorySessionService`.
- Consume `run_async` events until a final response is available.
- Retry transient failures with exponential backoff.
- Persist raw responses and schema status before merge.
- Support either `api_base` or `base_url` through configuration until the live probe verifies which parameter works with the installed versions and endpoint.

## Probe Requirements

Before broad model calls, Phase 3 must verify:

- Whether `LiteLlm` works with `api_base` or `base_url` for the custom endpoint.
- Whether ADK `output_schema` works with the selected model and endpoint.
- Whether PDF snippets, image crops, text payloads, or hybrid payloads are accepted.
- Whether raw response logging avoids secrets.

## Consequences

- Parser code depends on a small project adapter, not direct ADK calls spread across modules.
- If ADK `output_schema` is unsupported, Stage 2 falls back to schema-in-prompt plus Pydantic validation.
- Default concurrency remains `1` until endpoint limits are measured.

## Implementation Update

Implemented in `src/clean_parse_frtb_llm/adk_runtime.py`:

- `FRTB_LLM_RUNTIME=mock|adk` now controls whether Stage 2 uses the offline mock runner or ADK runtime.
- Normal tests and prototype runs default to `mock` and do not require credentials.
- Network commands require `FRTB_LLM_RUNTIME=adk`, `FRTB_LLM_API_BASE`, and `FRTB_LLM_API_KEY`.
- `create_model(settings)` passes either `api_base` or `base_url` into ADK `LiteLlm` according to `FRTB_LLM_ENDPOINT_PARAMETER`.
- `create_region_parser_agent(settings)` creates a bounded-region `LlmAgent`.
- `run_agent_get_output(...)` uses `Runner`, `InMemorySessionService`, and `runner.run_async(...)`, then captures the final response event.
- The adapter uses prompt-schema-plus-Pydantic validation as the default structured-output path.
- Markdown JSON fence stripping and embedded-object fallback parsing are implemented and tested.

Still unverified because no live credentialed probe was run:

- Whether this endpoint works with `api_base` or `base_url` in ADK 2.1.0 plus LiteLLM 1.82.2.
- Whether ADK `output_schema` works with the selected endpoint.
- Whether image/PDF inputs work with the selected endpoint.

## Live Probe Update

Verified with local `.env` on 2026-05-28:

```text
FRTB_LLM_RUNTIME=adk FRTB_LLM_MAX_RETRIES=0 FRTB_LLM_TIMEOUT_SECONDS=60 uv run clean-parse-frtb-llm probe-runtime --llm-output output-llm-prototype
```

Result:

- Runtime: `adk`.
- Model: `zai/glm-5.1`.
- Endpoint parameter: `api_base`.
- Input: `llm-input:article-115:v1`.
- Status: `pass`.
- Returned payload keys matched the expected `RegionParsePayload` shape.

Probe observations:

- The endpoint is reachable and works with ADK `LiteLlm(api_base=...)`.
- The model may emit reasoning text before the JSON object. Stage 2 now extracts the valid `RegionParsePayload` object from noisy responses before Pydantic validation.
- A default probe with `FRTB_LLM_MAX_RETRIES=3` and `FRTB_LLM_TIMEOUT_SECONDS=120` exceeded a 180 second shell timeout on one run after ADK cancelled the root agent. For probe/debug runs, bounded settings are preferable until endpoint latency is measured.
- ADK `output_schema` remains untested.
- Image/PDF input support remains untested.
