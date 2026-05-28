---
name: LLM Harness Agent Decision
description: Decision record for harness-run LLM parsing and validation agents.
id: 20260528-0116-llm-harness-agents
version: 1
status: draft
tags:
    - decision-record
    - llm
    - agents
    - validation
context_dependencies:
    - workspace/2026-05-27-init/IP01-clean-parse-frtb-eu-rules.md
last_updated: 2026-05-28T01:16:07-04:00
---

# LLM Harness Agent Decision

## Decision

Implement LLM-assisted work as repo-versioned harness agent definitions plus structured input/result files.

Initial agent definitions:

- `agents/llm-parse-repair.md`
- `agents/llm-validation-review.md`

The parser prepares tasks with `clean-parse-frtb prepare-agent-inputs`. Harness execution happens outside core parser logic. Proposed results can be merged only through explicit result files and `clean-parse-frtb merge-agent-results`.

## Boundaries

- Deterministic code owns canonical IDs, hierarchy construction, reference resolution, and output writing.
- Agent output may propose issue records, findings, or small patches.
- Agent output must include source anchors and confidence.
- Agent output must not directly overwrite canonical JSON/JSONL.
