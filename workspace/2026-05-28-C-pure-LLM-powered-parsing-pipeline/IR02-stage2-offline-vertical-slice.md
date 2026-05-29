---
name: Stage 2 Offline Vertical Slice Implementation Record
description: Checkpoint for Stage 2 loader, prototype input builder, mock region runner, merge, validation, comparison, CLI wiring, and Article 115/325 tests.
id: 20260528-stage-2-offline-vertical-slice-ir
version: 1
status: draft
tags:
  - implementation-record
  - llm
  - phase-1
  - phase-2
  - vertical-slice
context_dependencies:
  - workspace/2026-05-28-C-pure-LLM-powered-parsing-pipeline/IP01-stage-2-llm-parsing-package.md
  - workspace/2026-05-28-C-pure-LLM-powered-parsing-pipeline/DR03-stage-2-llm-parser-architecture.md
  - workspace/2026-05-28-C-pure-LLM-powered-parsing-pipeline/DR04-google-adk-custom-litellm-runtime.md
last_updated: 2026-05-28T00:00:00-04:00
---

# Stage 2 Offline Vertical Slice Implementation Record

## Phase

This checkpoint covers Phase 1 and Phase 2 acceptance criteria, plus a deliberately offline vertical slice through parts of Phases 4, 5, 6, 7, and 8.

Phase 3 live ADK/LiteLLM runtime probing was not performed in this checkpoint.

## What Was Built

- Wired `clean-parse-frtb-llm` CLI commands to real Stage 2 implementations:
  - `inspect-stage1`
  - `build-inputs`
  - `run-regions`
  - `merge`
  - `validate`
  - `compare`
  - `run-all`
- Added Stage 2 schema models in `src/clean_parse_frtb_llm/schemas.py` for:
  - Stage 1 readiness summaries.
  - LLM run records.
  - LLM input records.
  - Region parse payloads.
  - Response records.
  - Validation and comparison summaries.
- Added `Stage1Artifacts` loading in `stage1_loader.py` with:
  - Required artifact checks.
  - JSON/JSONL loading.
  - Checksums for required Stage 1 files.
  - Node/snippet indexes.
  - Article lookup by number.
  - Stage 1 count summary.
- Added deterministic prototype input building in `input_builder.py`:
  - `prototype` selects Article 115 and Article 325.
  - Each input includes source node ID, snippet IDs, page numbers, bboxes, input mode, prompt/schema IDs, Stage 1 context, and an input hash.
  - Writes `llm-run.json` and `llm-inputs.jsonl`.
- Added prompt/schema rendering in `prompts.py`.
- Added offline mock region execution in `region_runner.py`:
  - Reads `llm-inputs.jsonl`.
  - Produces schema-validated `RegionParsePayload` from Stage 1 context.
  - Writes raw response JSON under `FRTB_LLM_RAW_RESPONSE_DIR`.
  - Writes `llm-responses.jsonl`.
  - Supports `--resume` for valid cached responses.
- Added candidate output assembly in `merge.py`:
  - Writes `llm-nodes.jsonl`.
  - Writes `llm-references.jsonl`.
  - Writes empty first-class `llm-formulas.jsonl` and `llm-tables.jsonl` placeholders.
  - Writes `llm-issues.jsonl`.
  - Writes page-level `pages/page-NNNN.llm.json` and `pages/page-NNNN.llm.md`.
- Added Stage 2 validation in `validation.py`:
  - JSON/JSONL parseability checks.
  - Unique candidate node ID check.
  - Provenance coverage check.
  - Response status check.
  - Writes `llm-validation-summary.json`.
- Added Stage 1 versus Stage 2 comparison in `comparison.py`:
  - Checks candidate nodes map back to existing Stage 1 nodes.
  - Writes comparison summary to both `llm_output` and `comparison_output`.
- Added tests in `tests/llm/test_stage2_pipeline.py` for:
  - Stage 1 artifact loading and checksum capture.
  - Article 115 and Article 325 prototype path.
  - Mock region execution.
  - Merge, validation, and comparison outputs.
- Updated Ruff config to exclude copied ADK playground reference material under `workspace/**/references/**` from project linting.

## Prototype Run Results

Commands run against current Stage 1 `output/`:

```text
uv run clean-parse-frtb-llm inspect-stage1 --stage1-output output
uv run clean-parse-frtb-llm run-all --stage1-output output --llm-output output-llm-prototype --pages prototype --no-resume
uv run clean-parse-frtb-llm compare --stage1-output output --llm-output output-llm-prototype --comparison-output output-comparison
```

Observed Stage 1 readiness counts:

- Nodes: 6,851.
- References: 7,672.
- Snippets: 10,625.
- Issues: 6,640.
- Pages: 895.
- Stage 1 validation status: `warning`, due to existing `node_label_id_consistency` warning.

Observed Stage 2 prototype results:

- Inputs: 2.
- Responses: 2.
- Candidate nodes: 2.
- Candidate references: 3.
- Candidate issues: 0.
- Stage 2 validation status: `pass`.
- Stage 1/Stage 2 comparison status: `pass`.
- Covered Stage 1 candidate roots: Article 115 and Article 325.

## Validation

Commands run:

```text
uv run ruff check src/clean_parse_frtb_llm tests/llm
uv run pytest tests/llm
uv run ruff check .
uv run pytest
```

Results:

- Stage 2 Ruff check passed.
- Stage 2 tests passed: 8 tests.
- Full Ruff check passed after excluding reference playground code.
- Full test suite passed: 30 tests.

## Deviations

- The checkpoint combines several planned phase slices after the prior instruction to continue implementation, rather than producing separate IR files for every partial phase.
- Phase 3 was intentionally skipped. No live ADK/LiteLLM endpoint call was made, and `probe-runtime` remains a credential-checking placeholder.
- Prototype input selection currently targets Article 115 and Article 325 only, not all IP examples such as Article 18, formula regions, table regions, display-spaced headings, and Annex IV row candidates.
- The current runner is an offline mock runner. It validates payload structure and output plumbing but does not yet call Google ADK or LiteLLM.
- Cache behavior is minimal: `--resume` reuses valid existing `llm-responses.jsonl` rows by input ID and hash. Full cache-key semantics from the IP are not implemented yet.
- Candidate merge currently creates one candidate node per input region and does not yet build a fully independent Stage 2 hierarchy from LLM `structure` spans.
- `llm-formulas.jsonl` and `llm-tables.jsonl` are emitted as parseable empty files. Formula/table extraction is not implemented yet.
- Reference extraction is intentionally simple in the mock runner. It preserves candidates but does not yet resolve Stage 2 targets.
- `raw_response_dir` still follows settings, so default raw responses are written under `output-llm-cache/raw-responses` rather than inside each `llm_output` directory.

## Open Items For Next Phase

- Implement and explicitly probe the ADK/LiteLLM runtime adapter.
- Verify whether ADK v2.1.0 accepts `api_base` or `base_url` for the custom endpoint and update `DR04`.
- Decide whether raw responses should remain in `FRTB_LLM_RAW_RESPONSE_DIR` or be made run-local under each `llm_output`.
- Expand prototype selection beyond Article 115 and Article 325 to cover Article 18, display-spaced headings, formulas, tables, dense references, and Annex IV.
- Replace mock reference extraction with deterministic resolution against candidate Stage 2 inventory.
- Add real formula/table payload extraction and provenance checks.

## Phase Gate

Offline vertical-slice acceptance criteria are met for Article 115 and Article 325. Proceed to live ADK/LiteLLM runtime probing only after credentials and endpoint settings are available.
