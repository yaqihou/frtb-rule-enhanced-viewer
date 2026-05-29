---
name: Stage 2 LLM Parser Architecture Decision
description: Decision record for adding a separate Stage 2 ADK/LiteLLM parser package over deterministic Stage 1 PDF artifacts.
id: 20260528-1559-stage-2-llm-parser-architecture
version: 1
status: draft
tags:
  - decision-record
  - llm
  - architecture
  - frtb
context_dependencies:
  - workspace/2026-05-28-C-pure-LLM-powered-parsing-pipeline/planl.md
  - workspace/2026-05-28-C-pure-LLM-powered-parsing-pipeline/IP01-stage-2-llm-parsing-package.md
  - workspace/2026-05-28-C-pure-LLM-powered-parsing-pipeline/references/playground-GoogleADK/
last_updated: 2026-05-28T15:59:24-04:00
---

# Stage 2 LLM Parser Architecture Decision

## Context

Stage 1 already produces PDF-first artifacts with page provenance, deterministic hierarchy, references, validation, and geometry snippets. The new LLM work should improve bounded legal text interpretation without weakening Stage 1 provenance or overwriting canonical outputs prematurely.

The referenced Google ADK playground uses a practical pattern: deterministic baseline, LLM judge/parser, then deterministic assembly.

## Decision

Add Stage 2 as a separate package, `clean_parse_frtb_llm`, that consumes Stage 1 outputs and writes candidate `llm-*` outputs under separate directories.

The core flow is:

```text
Stage 1 deterministic parse + geometry -> Stage 2 ADK/LiteLLM bounded-region parser -> deterministic assembly, validation, comparison
```

Stage 2 must not mutate Stage 1 outputs during normal development runs. Any promotion into canonical `output/` requires a later explicit decision.

## Consequences

- Stage 1 remains the authoritative evidence and baseline layer.
- Stage 2 can iterate on LLM parsing without destabilizing current outputs.
- LLM results are auditable through input records, response checkpoints, raw responses, and validation issues.
- Runtime dependencies such as Google ADK and LiteLLM stay out of Stage 1 imports.

## Trade-Offs

- Separate outputs add comparison and promotion work.
- The package boundary adds some duplication, especially around JSONL models and validation helpers.
- Keeping Stage 1 and Stage 2 side by side is safer than an immediate replacement while model behavior is still being characterized.
