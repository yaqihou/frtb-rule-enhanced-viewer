---
name: Stage 2 LLM Parsing Package Implementation Plan
description: Detailed implementation plan for building a separate Google ADK and custom LiteLLM Stage 2 parser that consumes deterministic Stage 1 PDF artifacts and emits candidate LLM-derived legal parse outputs with validation and comparison.
id: 20260528-1559-stage-2-llm-parsing-package-ip
version: 1
status: draft
tags:
  - implementation-plan
  - llm
  - google-adk
  - litellm
  - pdf
  - frtb
  - legal-document-parsing
  - structured-extraction
context_dependencies:
  - workspace/2026-05-28-C-pure-LLM-powered-parsing-pipeline/planl.md
  - workspace/2026-05-28-C-pure-LLM-powered-parsing-pipeline/references/playground-GoogleADK/
  - workspace/2026-05-28-B-track-2-PDF-snippet/plan.md
  - workspace/2026-05-27-init/IP01-clean-parse-frtb-eu-rules.md
  - output/document.json
  - output/pages/
  - output/snippets.jsonl
  - output/nodes.jsonl
  - output/references.jsonl
  - output/issues.jsonl
  - output/validation-summary.json
last_updated: 2026-05-28T15:59:24-04:00
---

# Stage 2 LLM Parsing Package Implementation Plan

## 1. Purpose

This document decomposes the Stage 2 LLM parsing package into implementable phases. Stage 2 must consume the existing deterministic Stage 1 outputs and produce candidate LLM-derived legal parse outputs without overwriting canonical Stage 1 artifacts.

The implementation should adapt the proven pattern from `references/playground-GoogleADK/`:

```text
deterministic baseline -> ADK/LiteLLM judge or parser -> deterministic assembly
```

For this project, that becomes:

```text
Stage 1 PDF extraction, snippets, nodes, references, issues -> ADK/LiteLLM bounded-region parser -> Stage 2 candidate outputs, validation, and comparison
```

## 2. Scope

### 2.1. In Scope

- Add Stage 2 dependencies and configuration.
- Create a separate `clean_parse_frtb_llm` package.
- Load and validate Stage 1 output artifacts.
- Build model-ready region inputs from Stage 1 snippets and page bboxes.
- Implement an ADK/LiteLLM runtime adapter based on the playground runner pattern.
- Implement prompt templates and Pydantic schemas for bounded legal region parsing.
- Cache and checkpoint all model calls.
- Merge validated region payloads into candidate Stage 2 records.
- Validate Stage 2 output independently.
- Compare Stage 2 output against Stage 1 baseline metrics.
- Support prototype and full-document runs with resume.

### 2.2. Out Of Scope

- Replacing Stage 1 outputs automatically.
- Removing deterministic Stage 1 parser logic.
- Resolving external legal references online.
- Fine-tuning or training a model.
- Building a database-backed service.
- Making the frontend viewer consume Stage 2 outputs before a promotion decision.

## 3. Reference Code Findings

The playground codebase contributes these implementation details:

- `pyproject.toml` uses `google-adk>=1.27.1` and `litellm==1.82.2`.
- `qmm_pipeline/triage_agents.py` builds a `LiteLlm` model with endpoint URL and API key loaded from environment.
- `qmm_pipeline/judge_agents.py` creates `LlmAgent` instances with `generate_content_config=types.GenerateContentConfig(...)` and `output_key=...`.
- `qmm_pipeline/manager_agents.py` uses `Runner`, `InMemorySessionService`, and `runner.run_async(...)` to execute agents programmatically.
- `manager_agents.py` retries timeout, connection, 429/rate, network, and 500/server failures with exponential backoff.
- `manager_agents.py` strips Markdown JSON fences before parsing model output.
- `run_pipeline.py` supports `--resume` by loading checkpoint files and skipping completed stages.
- `DR01--llm-as-judge-architecture.md` records the useful sequential pattern: deterministic rule output, LLM validation/correction, deterministic assembly.

Implementation implication: Stage 2 should not invent a new orchestration style. It should reuse the ADK runner/session pattern, retry semantics, JSON-output parsing fallback, checkpoint/resume structure, and deterministic assembly boundary.

## 4. Target Repository Changes

### 4.1. Dependencies

Update `pyproject.toml` with Stage 2 dependencies:

```toml
dependencies = [
    ...
    "google-adk>=1.27.1",
    "litellm==1.82.2",
    "python-dotenv>=1.0.0",
]
```

The playground used `dotenv>=0.9.9`. This project should prefer the standard `python-dotenv` package unless a compatibility check shows the playground dependency is required.

Keep the existing project Python floor at `>=3.12` unless `google-adk` or `litellm` requires a higher version during `uv sync`.

Add a script entry point:

```toml
[project.scripts]
clean-parse-frtb = "clean_parse_frtb.cli:app"
clean-parse-frtb-llm = "clean_parse_frtb_llm.cli:app"
```

### 4.2. Package Layout

Add:

```text
src/clean_parse_frtb_llm/
    __init__.py
    cli.py
    config.py
    stage1_loader.py
    input_builder.py
    schemas.py
    prompts.py
    adk_runtime.py
    cache.py
    region_runner.py
    merge.py
    validation.py
    comparison.py
```

Module responsibilities:

- `cli.py`: Typer command surface for Stage 2.
- `config.py`: `.env` loading, environment parsing, defaults, and redacted config reporting.
- `stage1_loader.py`: Reads Stage 1 artifacts and builds indexes.
- `input_builder.py`: Builds LLM input records and optional input assets.
- `schemas.py`: Pydantic models for inputs, responses, region payloads, candidate nodes, references, formulas, tables, issues, validation, and comparison.
- `prompts.py`: Versioned prompt templates and schema text rendering.
- `adk_runtime.py`: ADK `LlmAgent`, `Runner`, `InMemorySessionService`, event consumption, retry, and JSON parsing.
- `cache.py`: Cache keys, raw response paths, response checkpoint index, and replay mode.
- `region_runner.py`: Work queue processing with concurrency control.
- `merge.py`: Deterministic assembly of candidate Stage 2 outputs.
- `validation.py`: Stage 2 validation checks.
- `comparison.py`: Stage 1 versus Stage 2 metric comparison.

### 4.3. Tests

Add:

```text
tests/llm/
    test_config.py
    test_stage1_loader.py
    test_input_builder.py
    test_schemas.py
    test_prompts.py
    test_cache.py
    test_adk_runtime_mock.py
    test_region_runner.py
    test_merge.py
    test_validation.py
    test_comparison.py
```

No unit test should require a network call. Live endpoint checks belong to explicit `probe-runtime` commands.

## 5. Output Contracts

Stage 2 writes to a separate output directory.

```text
output-llm-prototype/
    llm-run.json
    llm-inputs.jsonl
    llm-responses.jsonl
    llm-nodes.jsonl
    llm-references.jsonl
    llm-tables.jsonl
    llm-formulas.jsonl
    llm-issues.jsonl
    llm-validation-summary.json
    llm-comparison-summary.json
    assets/
        inputs/
    pages/
        page-0001.llm.json
        page-0001.llm.md
```

### 5.1. Run Record: `llm-run.json`

Required fields:

- `schema_version`
- `run_id`
- `created_at`
- `stage1_output_path`
- `stage1_input_checksums`
- `model`
- `provider`
- `api_base_label`
- `endpoint_parameter`
- `input_mode`
- `prompt_template_ids`
- `schema_ids`
- `cache_dir`
- `raw_response_dir`
- `concurrency`
- `batch_size`
- `timeout_seconds`
- `max_retries`
- `counts`
- `status`

Secrets must never be written.

### 5.2. Input Records: `llm-inputs.jsonl`

Each record represents one model-call input derived from Stage 1 snippets.

Required fields:

- `id`
- `document_id`
- `stage1_run_id`
- `source_snippet_ids`
- `page_numbers`
- `bboxes`
- `input_mode`
- `input_asset_paths`
- `stage1_context`
- `neighbor_snippet_ids`
- `prompt_template_id`
- `schema_id`
- `input_sha256`
- `status`
- `issues`

### 5.3. Response Records: `llm-responses.jsonl`

Each record represents one model-call result or failure checkpoint.

Required fields:

- `id`
- `input_id`
- `input_sha256`
- `model`
- `provider`
- `created_at`
- `raw_response_path`
- `parsed_payload_path` if payloads are stored separately
- `status`: `valid`, `schema_invalid`, `json_invalid`, `retry_exhausted`, `blocked`, `cached`, or `skipped`
- `attempt_count`
- `usage`
- `latency_ms`
- `issues`

### 5.4. Region Parse Payload

The model output is validated against Pydantic before merge.

Top-level fields:

- `region_kind`
- `visible_text`
- `clean_text`
- `structure`
- `references`
- `formulas`
- `tables`
- `footnotes`
- `quality`

Every subrecord must have confidence and source-span information where available. Provenance is attached through the input record and copied into merged records.

### 5.5. Candidate Records

Stage 2 candidate records are prefixed with `llm-` to avoid confusing them with canonical Stage 1 outputs.

- `llm-nodes.jsonl`: candidate legal hierarchy and cleaned text.
- `llm-references.jsonl`: candidate references with deterministic resolution status.
- `llm-formulas.jsonl`: formulas as first-class records, not only enrichments.
- `llm-tables.jsonl`: structured tables and Annex IV candidates.
- `llm-issues.jsonl`: model, merge, validation, and comparison issues.

## 6. Configuration Contract

Add `.env.example` entries:

```text
FRTB_LLM_API_BASE=https://example-compatible-endpoint/v1
FRTB_LLM_API_KEY=
FRTB_LLM_MODEL=openai/your-model-name
FRTB_LLM_ENDPOINT_PARAMETER=api_base
FRTB_LLM_TIMEOUT_SECONDS=120
FRTB_LLM_MAX_RETRIES=3
FRTB_LLM_RETRY_DELAY_SECONDS=5
FRTB_LLM_CONCURRENCY=1
FRTB_LLM_BATCH_SIZE=1
FRTB_LLM_CACHE_DIR=output-llm-cache
FRTB_LLM_RAW_RESPONSE_DIR=output-llm-cache/raw-responses
FRTB_LLM_INPUT_MODE=image_crop
FRTB_LLM_VERBOSE=1
```

Config rules:

- Load `.env` with `load_dotenv()` before reading env vars.
- Require API base, API key, and model only for commands that make network calls.
- Redact API key in logs and `llm-run.json`.
- Default concurrency is `1`.
- Validate concurrency is positive.
- Validate input mode is one of `pdf_snippet`, `page_pdf_with_bbox`, `image_crop`, `text_with_bbox`, or `hybrid`.

## 7. Command Surface

Implement these commands:

```text
uv run clean-parse-frtb-llm inspect-stage1 --stage1-output output
uv run clean-parse-frtb-llm build-inputs --stage1-output output --llm-output output-llm-prototype --pages prototype
uv run clean-parse-frtb-llm probe-runtime --llm-output output-llm-prototype
uv run clean-parse-frtb-llm run-regions --llm-output output-llm-prototype --inputs output-llm-prototype/llm-inputs.jsonl --resume
uv run clean-parse-frtb-llm merge --llm-output output-llm-prototype
uv run clean-parse-frtb-llm validate --llm-output output-llm-prototype
uv run clean-parse-frtb-llm compare --stage1-output output --llm-output output-llm-prototype --comparison-output output-comparison
uv run clean-parse-frtb-llm run-all --stage1-output output --llm-output output-llm-full --pages all --resume
```

Command behavior:

- `inspect-stage1`: read Stage 1 outputs, validate presence, print counts, and write no model outputs.
- `build-inputs`: build `llm-run.json`, assets if needed, and `llm-inputs.jsonl`.
- `probe-runtime`: run one minimal ADK/LiteLLM structured call and record runtime findings.
- `run-regions`: process `llm-inputs.jsonl` with cache, retry, and response checkpointing.
- `merge`: build candidate `llm-*` records from valid region responses.
- `validate`: validate Stage 2 records.
- `compare`: compare Stage 2 candidate output to Stage 1 baseline.
- `run-all`: perform build-inputs, run-regions, merge, validate, and compare in sequence.

## 8. Implementation Phases

### Phase 0: Records, Dependencies, And Package Skeleton

Goal: establish the Stage 2 architecture and dependency boundary.

Tasks:

- Create `DR03-stage-2-llm-parser-architecture.md`.
- Create `DR04-google-adk-custom-litellm-runtime.md` as a draft with unresolved runtime probe fields.
- Update `pyproject.toml` with ADK/LiteLLM/dotenv dependencies and `clean-parse-frtb-llm` script.
- Run `uv sync`.
- Add `.env.example` with Stage 2 variables and no secrets.
- Add `src/clean_parse_frtb_llm/` package skeleton.
- Add CLI with commands stubbed enough to show help.
- Add no-network smoke tests for imports and CLI help.

Expected outputs:

- Updated `pyproject.toml` and `uv.lock`.
- Stage 2 package skeleton.
- `.env.example`.
- `DR03` and draft `DR04`.

Acceptance criteria:

- `uv run clean-parse-frtb-llm --help` works.
- `uv run pytest tests/llm/test_config.py` or equivalent smoke tests pass.
- Stage 1 package does not import Google ADK.
- `FRTB_LLM_CONCURRENCY` defaults to `1`.

Phase gate:

- Produce `IR01-stage-2-package-skeleton.md` before moving to Phase 1.

### Phase 1: Configuration And Stage 1 Artifact Loader

Goal: make Stage 2 capable of reading deterministic Stage 1 outputs as its input API.

Tasks:

- Implement `LlmSettings` in `config.py`.
- Implement redacted config serialization.
- Implement Stage 1 artifact models or typed wrappers in `schemas.py` where useful.
- Implement `Stage1Artifacts` loader in `stage1_loader.py`.
- Read `document.json`, `snippets.jsonl`, `nodes.jsonl`, `references.jsonl`, `issues.jsonl`, `validation-summary.json`, and page JSON/Markdown paths.
- Build indexes by snippet ID, node ID, page number, and source node ID.
- Compute checksums for required Stage 1 files.
- Implement `inspect-stage1`.

Expected outputs:

- Loader code.
- Unit tests for missing files, parse failures, index construction, and checksum capture.
- `inspect-stage1` count report.

Acceptance criteria:

- Stage 2 fails fast with actionable errors if required Stage 1 artifacts are missing.
- Loader can read current `output/` without network access.
- Loader reports current counts for pages, snippets, nodes, references, and issues.
- Stage 1 checksums can be written to a run record.

Phase gate:

- Produce `IR02-stage1-artifact-loader.md` with counts and deviations.

### Phase 2: LLM Input Builder And Asset Strategy

Goal: convert Stage 1 geometry snippets into auditable model-call inputs.

Tasks:

- Implement `LlmInputRecord` schema.
- Implement deterministic input ID grammar.
- Implement prototype page/snippet selector.
- Select at least these prototype cases: Article 18, a display-spaced section heading, one formula region, one table region, one Annex IV row candidate, and one dense-reference region.
- Implement input grouping rules for heading/title, formula definitions, table spans, and multi-page fragments.
- Implement configured input modes, starting with `text_with_bbox` and `image_crop` if image rendering is straightforward from existing PyMuPDF dependency.
- Write `assets/inputs/` only when the selected input mode requires generated assets.
- Hash prompts, metadata, and asset bytes.
- Write `llm-inputs.jsonl` and update `llm-run.json`.

Expected outputs:

- `output-llm-prototype/llm-run.json`.
- `output-llm-prototype/llm-inputs.jsonl`.
- Optional `output-llm-prototype/assets/inputs/`.

Acceptance criteria:

- Prototype input generation is deterministic across reruns.
- Every input includes source snippet IDs, page numbers, bboxes, prompt ID, schema ID, input mode, and hash.
- Invalid or missing snippet/page links become issues or hard errors depending on severity.

Phase gate:

- Produce `IR03-llm-input-builder.md` with selected prototype inputs and input-mode rationale.

### Phase 3: ADK/LiteLLM Runtime Adapter And Probe

Goal: implement the programmatic ADK runner and prove the custom LiteLLM endpoint path.

Tasks:

- Implement `create_model(settings)` with configurable `base_url` versus `api_base` parameter.
- Implement `create_region_parser_agent(settings)`.
- Implement `run_agent_get_output(...)` modeled after playground `manager_agents.py`.
- Use `Runner`, `InMemorySessionService`, `types.UserContent`, and `types.Part`.
- Capture final response from `event.is_final_response()`.
- Capture verbose event text, function calls, and function responses where available.
- Implement retry/backoff for timeout, connection, 429/rate, network, and 500/server errors.
- Implement JSON parsing with Markdown code-fence stripping.
- Implement mock runtime for tests.
- Implement `probe-runtime` with one minimal schema-controlled request.
- Record whether `output_schema` works with the endpoint.
- Record whether file/image inputs work with the endpoint.

Expected outputs:

- `adk_runtime.py`.
- Runtime probe output under `output-llm-prototype/`.
- Updated `DR04-google-adk-custom-litellm-runtime.md` with verified settings.

Acceptance criteria:

- No-network tests pass through mock runtime.
- Live probe can be run explicitly when credentials are present.
- Actual working endpoint parameter, `base_url` or `api_base`, is documented.
- Actual structured-output mode is documented: ADK `output_schema` or prompt-schema-plus-Pydantic fallback.
- Default concurrency remains `1`.

Phase gate:

- Produce `IR04-adk-litellm-runtime-probe.md` before broad model calls.

### Phase 4: Prompt Templates, Schemas, Cache, And Region Runner

Goal: run bounded region parsing reliably with caching, schema validation, and checkpoints.

Tasks:

- Implement Pydantic schemas for region parse payloads.
- Implement prompt templates with stable IDs.
- Render schema text for fallback mode.
- Implement raw response persistence under `FRTB_LLM_RAW_RESPONSE_DIR`.
- Implement cache keys using input hash, model, endpoint label, prompt ID, schema ID, and input mode.
- Implement `llm-responses.jsonl` checkpoint writing.
- Implement replay mode that returns cached valid responses without network calls.
- Implement `run-regions` with `asyncio.Semaphore(settings.concurrency)`.
- When concurrency is `1`, run sequentially for simpler failure recovery.
- Convert invalid JSON, schema failures, retry exhaustion, and blocked calls into response statuses and `llm-issues.jsonl` records.

Expected outputs:

- Validated response records for prototype inputs.
- Raw response JSON files.
- Stage 2 issue records for failures.

Acceptance criteria:

- No free-form model output enters merge logic.
- Rerunning with `--resume` skips valid cached responses.
- Corrupt cache records are detected and re-run or reported.
- Prototype region responses validate against Pydantic or produce explicit issues.

Phase gate:

- Produce `IR05-structured-region-runner.md` with response counts and failure modes.

### Phase 5: Candidate Page And Node Assembly

Goal: merge valid region payloads into Stage 2 page and node outputs.

Tasks:

- Implement page-level merge into `pages/page-NNNN.llm.json`.
- Implement readable page Markdown as `pages/page-NNNN.llm.md`.
- Implement candidate node boundary construction from LLM `structure` records.
- Use Stage 1 hierarchy as hints but not as forced truth.
- Assign Stage 2 candidate IDs deterministically.
- Preserve source input IDs, response IDs, snippet IDs, page numbers, and bboxes.
- Create issues for conflicting boundaries, missing text, duplicate spans, and Stage 1/Stage 2 hierarchy disagreement.
- Include explicit Article 18 spot-check logic in tests or validation fixtures.

Expected outputs:

- `llm-nodes.jsonl`.
- `pages/page-NNNN.llm.json` for prototype pages.
- `pages/page-NNNN.llm.md` for prototype pages.

Acceptance criteria:

- Prototype LLM page artifacts are readable and traceable.
- Candidate nodes have deterministic order and source provenance.
- Candidate node parent-child links are internally consistent.
- Article 18 remains auditable against `Chapter 2 > Section 2`.

Phase gate:

- Produce `IR06-candidate-page-node-assembly.md`.

### Phase 6: References, Tables, Formulas, And Annex IV Candidates

Goal: transform LLM region payload subrecords into first-class Stage 2 records.

Tasks:

- Implement `llm-references.jsonl` from LLM reference mentions.
- Resolve internal references deterministically against the Stage 2 node inventory.
- Preserve unresolved and ambiguous references.
- Implement `llm-formulas.jsonl` from formula payloads.
- Implement `llm-tables.jsonl` from table payloads.
- Derive Annex IV correlation candidates from relevant table records.
- Add issues for low-confidence formulas, malformed table structures, missing source spans, and unresolved Annex IV current references.

Expected outputs:

- `llm-references.jsonl`.
- `llm-formulas.jsonl`.
- `llm-tables.jsonl`.
- Updated `llm-issues.jsonl`.

Acceptance criteria:

- Resolved references target existing Stage 2 nodes only.
- Ambiguous and unresolved references are retained.
- Formula and table records include source snippet provenance and confidence.
- Annex IV candidate coverage is measurable.

Phase gate:

- Produce `IR07-stage2-entities-and-references.md`.

### Phase 7: Stage 2 Validation

Goal: make Stage 2 output structurally safe and reviewable.

Tasks:

- Validate Stage 2 JSON and JSONL parseability.
- Validate `llm-run.json` contains Stage 1 checksums and redacted runtime config.
- Validate every input has page, bbox, snippet ID, prompt ID, schema ID, and hash.
- Validate every successful response has a valid parsed payload or linked issue.
- Validate cache integrity.
- Validate unique candidate IDs.
- Validate candidate parent-child consistency.
- Validate provenance and snippet coverage.
- Validate reference target integrity.
- Validate formula and table provenance.
- Validate cost, latency, retry, and failure metrics presence.
- Write `llm-validation-summary.json`.

Expected outputs:

- `llm-validation-summary.json`.
- Updated `llm-issues.jsonl`.

Acceptance criteria:

- Validation can run independently after merge.
- Critical failures are separated from warnings.
- Model-output failures are distinguishable from Stage 1 baseline issues.
- Validation status is machine-readable.

Phase gate:

- Produce `VR01-stage2-prototype-validation.md` after prototype validation.

### Phase 8: Stage 1 Comparison Harness

Goal: quantify whether Stage 2 improves or regresses the parse.

Tasks:

- Compare Stage 1 and Stage 2 node counts by type.
- Compare reference counts by status and type.
- Compare issue counts by severity and type.
- Compare formula, table, and Annex IV candidate coverage.
- Compare selected page text divergence.
- Include spot checks: Article 18, display-spaced section headings, formula-heavy pages, dense reference pages, and Annex IV pages.
- Write `llm-comparison-summary.json`.

Expected outputs:

- `llm-comparison-summary.json`.
- Optional human-readable comparison report.

Acceptance criteria:

- Comparison identifies clear wins, losses, and unresolved review areas.
- Regressions are visible before full-document execution.
- Comparison can be run without network access after Stage 2 outputs exist.

Phase gate:

- Produce `IR08-stage1-stage2-comparison.md`.

### Phase 9: Full-Document Stage 2 Run

Goal: run Stage 2 over the full document with cache-backed resumability and conservative API usage.

Tasks:

- Build full-document `llm-inputs.jsonl` under `output-llm-full/`.
- Run region parsing with concurrency `1` by default.
- Resume from cache after interruption.
- Write full `llm-responses.jsonl` and raw response files.
- Merge full candidate outputs.
- Run validation and comparison.
- Record cost, latency, retry, failure, skipped, and cache-hit metrics.

Expected outputs:

- Complete Stage 2 output tree under `output-llm-full/`.
- Full validation summary.
- Full comparison summary.

Acceptance criteria:

- Full run completes or resumes without losing prior model outputs.
- Every selected input has a valid response, skip reason, or issue.
- Critical validation failures are fixed or documented as blockers.
- Full-document costs and runtime are recorded.

Phase gate:

- Produce `VR02-stage2-full-document-validation.md`.

### Phase 10: Promotion Review And Retrospective

Goal: decide what Stage 2 becomes in the project.

Tasks:

- Review representative pages in the PDF-first viewer.
- Review validation and comparison summaries.
- Decide one of these paths: promote Stage 2 to canonical output, keep Stage 2 as alternate output, use Stage 2 only for targeted repair/review, or defer promotion.
- If promoting, specify deterministic transformation into canonical `output/` contracts.
- Document known risks and remaining review queues.
- Create retrospective record.
- Move completed sprint docs to `dev-docs/` when sprint is complete.

Expected outputs:

- Promotion decision record or retrospective section.
- `RR01-stage2-llm-parsing-package.md`.

Acceptance criteria:

- Promotion decision is explicit.
- No Stage 2 output replaces Stage 1 output without a recorded decision.
- Future work has clear next steps.

## 9. Validation Matrix

| Area | Check | Failure Severity | Output |
| --- | --- | --- | --- |
| Stage 1 inputs | Required Stage 1 artifacts exist and parse | critical | `llm-validation-summary.json` |
| Stage 1 checksums | Stage 2 run metadata records input checksums | error | `llm-run.json` |
| Runtime config | Model, API base label, endpoint parameter, cache dir, and concurrency are recorded | error | `llm-run.json` |
| Secret handling | API key is not written to outputs | critical | validation report |
| Input traceability | Every LLM input has page, bbox, snippet ID, prompt ID, schema ID, and hash | error | `llm-issues.jsonl` |
| Asset integrity | Input asset paths and hashes match records | error | `llm-issues.jsonl` |
| Response status | Every input has a valid response, skip reason, or failure issue | error | `llm-validation-summary.json` |
| Schema validity | Every successful model response validates against Pydantic/JSON Schema | critical | `llm-issues.jsonl` |
| Cache integrity | Cached response hash matches input hash and model config | error | `llm-validation-summary.json` |
| Replayability | Run can be replayed from cache without new API calls | error | validation report |
| Text support | LLM text is traceable to source snippets and Stage 1 page context | warning/error | `llm-issues.jsonl` |
| Hallucination guard | Labels, references, formulas, or table cells without source support are flagged | error | `llm-issues.jsonl` |
| Candidate IDs | Candidate node IDs are unique | critical | `llm-validation-summary.json` |
| Hierarchy integrity | Parent-child links and paths are consistent | critical | `llm-validation-summary.json` |
| Provenance coverage | Every Stage 2 node/entity has page and snippet provenance | error | `llm-issues.jsonl` |
| Reference targets | Resolved internal references target existing Stage 2 nodes | critical | `llm-validation-summary.json` |
| Formula quality | Formula records have source text, normalized form or issue, confidence, and provenance | warning | `llm-issues.jsonl` |
| Table quality | Table records have headers/rows or a review issue | warning | `llm-issues.jsonl` |
| Annex IV coverage | Correlation candidates are parsed or represented as issues | warning | `llm-validation-summary.json` |
| Cost control | Token, latency, retry, and failure metrics are recorded | warning | `llm-run.json` |

## 10. Testing Plan

### 10.1. Unit Tests

- Config loading and redaction.
- Default concurrency equals `1`.
- Stage 1 artifact loading and checksum capture.
- JSONL readers and malformed input handling.
- Input ID and hash generation.
- Prompt template versioning.
- Pydantic schema validation for region parse payloads.
- Markdown JSON-fence stripping.
- Cache key generation and replay behavior.
- Mock ADK runtime success, retry, and failure paths.
- Merge rules for nodes, references, formulas, and tables.
- Validation checks.
- Comparison metrics.

### 10.2. Fixture Tests

- Article heading and body region.
- Display-spaced `S e c t i o n` heading region.
- Article 18 under Chapter 2 Section 2.
- Formula region with variable definitions.
- Simple table region.
- Annex IV correlation row region.
- Footnote region.
- Ambiguous reference region.
- Malformed model response fixture.
- Cached response with stale input hash.

### 10.3. Integration Tests

- Generate LLM inputs from existing Stage 1 prototype outputs.
- Run mock region parser and response checkpoint writer.
- Merge mock outputs into `llm-nodes.jsonl`, `llm-references.jsonl`, `llm-formulas.jsonl`, and `llm-tables.jsonl`.
- Validate prototype Stage 2 output.
- Compare prototype Stage 2 metrics against Stage 1 metrics.

### 10.4. Live Runtime Probe

Live runtime tests are explicit commands, not normal unit tests.

Minimum probe checks:

- `LiteLlm` accepts the configured endpoint parameter.
- ADK `Runner` returns a final response.
- `output_schema` either works or fails with a documented fallback.
- Timeout and retry settings are honored enough for controlled failure cases.
- Raw response logging works without leaking secrets.

## 11. Risks And Mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Endpoint cannot accept cropped PDF snippets | Preferred input mode may not work | Implement text and image fallback modes; record actual mode in `llm-run.json` |
| `base_url` versus `api_base` mismatch | Runtime setup fails | Centralize model factory and verify in Phase 3 |
| ADK `output_schema` unsupported with custom endpoint | Structured output is weaker | Use prompt schema plus Pydantic validation fallback |
| API concurrency limits are strict | Run fails or rate limits | Default concurrency to `1`; make higher values opt-in |
| LLM hallucinates legal content | Candidate output becomes unsafe | Source-support checks, Stage 1 comparison, low-confidence issues, no automatic promotion |
| Full run is expensive | Cost overruns | Prototype first, cache aggressively, track cost, parse selected snippets first |
| Cache becomes stale | Replay returns wrong output | Include input hash, model, prompt ID, schema ID, and input mode in cache keys |
| Stage 2 conflicts with Stage 1 | Promotion is risky | Keep separate outputs and require explicit promotion decision |

## 12. Definition Of Done

The Stage 2 implementation is done when:

- `clean-parse-frtb-llm` command exists and supports the planned command surface.
- Stage 2 dependencies and `.env.example` are committed without secrets.
- Stage 2 can inspect current Stage 1 outputs.
- Stage 2 can build deterministic LLM inputs from snippets and bboxes.
- ADK + custom LiteLLM runtime is proven or limitations are documented.
- Region parsing is cache-backed, resumable, and schema-validated.
- Candidate page, node, reference, formula, and table outputs can be built from prototype inputs.
- Stage 2 validation and comparison run without network access after model responses exist.
- Full-document execution is possible with concurrency `1`, resume, and cost metrics.
- Promotion decision is recorded before any canonical output replacement.
