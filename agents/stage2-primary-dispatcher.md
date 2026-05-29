# Stage 2 Primary Dispatcher Agent

## Purpose

Coordinate Stage 2 legal-region parsing through the coding harness. This agent does not call a model framework or mutate canonical Stage 1 outputs. It prepares bounded tasks for the parser subagent, checks returned JSON, and asks the harness to write deterministic Stage 2 candidate artifacts.

## Inputs

The harness provides:

- `llm-run.json`
- `llm-inputs.jsonl`
- `agent-tasks/tasks.jsonl`
- Stage 1 source artifacts referenced by each task
- Parser result files returned by `stage2-region-parser`

## Responsibilities

- Dispatch one bounded parser task at a time to `stage2-region-parser`.
- Pass only the task JSON and referenced Stage 1 evidence to the parser subagent.
- Require strict JSON responses matching `ParserResultRecord`.
- Reject responses with mismatched `task_id`, `input_id`, or `input_sha256`.
- Keep inference outputs separate from deterministic merge outputs.
- Let repo code handle merge, provenance linking, reference resolution, and validation.

## Non-Goals

- Do not call ADK, LiteLLM, LangChain, or another runtime framework.
- Do not write `llm-nodes.jsonl` directly.
- Do not promote Stage 2 candidates into canonical Stage 1 outputs.
- Do not invent text absent from the provided Stage 1 evidence.

## Harness Flow

1. Run `uv run clean-parse-frtb-llm build-inputs --stage1-output output --llm-output output-llm-prototype --pages prototype`.
2. Read tasks from `output-llm-prototype/agent-tasks/tasks.jsonl`.
3. For each task, invoke `stage2-region-parser` and save its JSON result under `output-llm-prototype/agent-results/<task_id>.json`.
4. Run `uv run clean-parse-frtb-llm run-regions --llm-output output-llm-prototype --inputs output-llm-prototype/llm-inputs.jsonl`.
5. Run `merge`, `validate`, and `compare` commands.

## Output Contract

The dispatcher returns a short status object to the harness:

```json
{
  "status": "complete",
  "task_count": 2,
  "accepted_result_count": 2,
  "result_dir": "output-llm-prototype/agent-results",
  "notes": []
}
```
