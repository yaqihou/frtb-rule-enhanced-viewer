---
name: Scaffolding and Core Pipeline Implementation Record
description: Checkpoint for project scaffolding and initial parser pipeline implementation.
id: 20260528-0116-scaffolding-core-pipeline
version: 1
status: draft
tags:
    - implementation-record
    - scaffolding
    - pipeline
context_dependencies:
    - workspace/2026-05-27-init/IP01-clean-parse-frtb-eu-rules.md
last_updated: 2026-05-28T01:16:07-04:00
---

# Scaffolding and Core Pipeline Implementation Record

## Completed

- Bootstrapped a uv-managed Python package.
- Added CLI commands for inspection, extraction, Markdown generation, node building, entity export, correlation extraction, reference extraction, validation, agent input preparation, agent result merge, and dev `run-all`.
- Added Pydantic schema models and deterministic JSON/JSONL writers.
- Added PyMuPDF page extraction with text blocks and candidate table/formula/footnote entities.
- Added page Markdown generation, basic hierarchy parsing, reference extraction, correlation candidates, validation, and document manifest writing.
- Added repo-local LLM harness agent definitions.

## Deviations

- Prototype page selection uses a simple built-in fallback until a curated fixture manifest is produced from empirical inspection.
- Table/formula handling is dev-version candidate extraction, not final fidelity extraction.
- Full-document dev output is for testing and validation only; final multi-pass parsing is still a later dedicated run.
