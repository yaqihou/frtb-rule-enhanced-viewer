---
name: Agent Harness Pivot Implementation Record
description: Implementation checkpoint for archiving the ADK pipeline and making agent plus harness orchestration the active Stage 2 inference path.
id: 20260528-stage2-agent-harness-pivot-ir
version: 1
status: draft
tags:
  - implementation-record
  - agent-harness
  - llm
context_dependencies:
  - workspace/2026-05-28-C-pure-LLM-powered-parsing-pipeline/DR05-agent-harness-orchestration.md
last_updated: 2026-05-28T00:00:00-04:00
---

# Agent Harness Pivot Implementation Record

## What Changed

- Archived ADK runtime code and tests under `workspace/2026-05-28-C-pure-LLM-powered-parsing-pipeline/archive/adk-pipeline/`.
- Removed `google-adk` and `litellm` from active `pyproject.toml` dependencies and refreshed `uv.lock`.
- Removed active ADK imports, runtime branching, credential settings, and `probe-runtime` from the Stage 2 CLI.
- Refocused Stage 2 config on deterministic harness directories:
  - `FRTB_LLM_ORCHESTRATOR=agent_harness`
  - `FRTB_LLM_AGENT_TASK_DIR=agent-tasks`
  - `FRTB_LLM_AGENT_RESULT_DIR=agent-results`
- Added active agent definitions:
  - `agents/stage2-primary-dispatcher.md`
  - `agents/stage2-region-parser.md`
  - `agents/stage2-parser-result.schema.json`
- Added `ParserTaskRecord` and `ParserResultRecord` schemas.
- Updated `build-inputs` to write parser tasks under `llm_output/agent-tasks/`.
- Updated `run-regions` to ingest harness parser results from `llm_output/agent-results/` when present, or fall back to the offline mock parser for tests.
- Kept deterministic merge, validation, and comparison code active.

## Current Harness Flow

```text
uv run clean-parse-frtb-llm build-inputs --stage1-output output --llm-output output-llm-prototype --pages prototype
```

The harness reads:

```text
output-llm-prototype/agent-tasks/tasks.jsonl
```

The harness writes parser results to:

```text
output-llm-prototype/agent-results/<task_id>.json
```

Then deterministic repo commands ingest and validate:

```text
uv run clean-parse-frtb-llm run-regions --llm-output output-llm-prototype --inputs output-llm-prototype/llm-inputs.jsonl
uv run clean-parse-frtb-llm merge --llm-output output-llm-prototype
uv run clean-parse-frtb-llm validate --llm-output output-llm-prototype
```

## Deviations

- Existing ADK records are retained as historical records rather than rewritten.
- `clean-parse-frtb-llm run-regions` still has a mock fallback so offline tests remain end-to-end without harness involvement.
- Result schema exists both as Pydantic models and as a JSON schema file for harness interoperability.

## Open Items

- Have the coding harness invoke `stage2-primary-dispatcher` and `stage2-region-parser` on Article 115 and Article 325 tasks.
- Add stricter validation for expected task count versus received parser result count.
- Add richer formula/table examples to the parser agent prompt.
- Add deterministic reference resolution against Stage 2 candidate nodes.
