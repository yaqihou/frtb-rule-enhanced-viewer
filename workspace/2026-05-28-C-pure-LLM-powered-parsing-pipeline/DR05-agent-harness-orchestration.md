---
name: Agent Harness Orchestration Decision
description: Decision to replace the ADK runtime pipeline with agent plus coding-harness orchestration for Stage 2 inference.
id: 20260528-stage2-agent-harness-orchestration
version: 1
status: accepted
tags:
  - decision-record
  - agent-harness
  - llm
context_dependencies:
  - workspace/2026-05-28-C-pure-LLM-powered-parsing-pipeline/DR04-google-adk-custom-litellm-runtime.md
  - workspace/2026-05-28-C-pure-LLM-powered-parsing-pipeline/IR03-adk-runtime-adapter.md
last_updated: 2026-05-28T00:00:00-04:00
---

# Agent Harness Orchestration Decision

## Context

The ADK/LiteLLM prototype proved that the configured endpoint can be reached, but the framework-based runtime introduced too much instability and implementation overhead. The project still needs LLM-assisted parsing, but the repository should focus on deterministic artifacts: Stage 1 evidence loading, task generation, provenance linking, merge, validation, and comparison.

## Decision

Replace the ADK runtime pipeline with an agent plus coding-harness orchestration model.

The active repo code will:

- Build parser tasks from Stage 1 outputs.
- Write task records under `llm_output/agent-tasks/`.
- Accept parser result JSON from the coding harness under `llm_output/agent-results/`.
- Validate result shape, `input_id`, and `input_sha256`.
- Link parsed content back to snippet IDs, pages, and bboxes.
- Merge valid parser results into `llm-*` candidate outputs.
- Validate and compare candidate outputs.

The coding harness will:

- Invoke `agents/stage2-primary-dispatcher.md`.
- Dispatch each task to `agents/stage2-region-parser.md`.
- Save parser result JSON files into the configured result directory.

## Consequences

- `google-adk` and `litellm` are removed from active project dependencies.
- ADK runtime code and tests are archived under `workspace/.../archive/adk-pipeline/`.
- The active CLI no longer has `probe-runtime` or credential-gated network commands.
- LLM credentials and runtime selection belong to the external harness, not this repo.
- The deterministic parts remain testable without network access.

## Active Contracts

- Primary dispatcher instructions: `agents/stage2-primary-dispatcher.md`.
- Region parser instructions: `agents/stage2-region-parser.md`.
- Parser result schema: `agents/stage2-parser-result.schema.json`.
- Task records: `ParserTaskRecord` in `src/clean_parse_frtb_llm/schemas.py`.
- Parser results: `ParserResultRecord` in `src/clean_parse_frtb_llm/schemas.py`.
