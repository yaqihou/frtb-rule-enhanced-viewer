---
name: Stage 2 LLM Parsing Package Plan
description: Strategy plan for adding a separate Google ADK and custom LiteLLM Stage 2 parsing package that consumes deterministic Stage 1 PDF geometry, page artifacts, and baseline parse metadata to produce cleaner LLM-derived legal parse outputs.
id: 20260528-llm-powered-parsing-pipeline-plan
version: 4
status: iterating
tags:
  - implementation-plan
  - llm
  - google-adk
  - litellm
  - pdf
  - geometry-anchors
  - legal-document-parsing
  - frtb
  - structured-extraction
context_dependencies:
  - workspace/2026-05-27-init/plan.md
  - workspace/2026-05-27-init/IP01-clean-parse-frtb-eu-rules.md
  - workspace/2026-05-28-B-track-2-PDF-snippet/plan.md
  - workspace/2026-05-28-C-pure-LLM-powered-parsing-pipeline/references/playground-GoogleADK/
  - data/original/EU-2026-06-16.pdf
last_updated: 2026-05-28T15:59:24-04:00
---

# Stage 2 LLM Parsing Package Plan

## 1. Purpose

The current deterministic pipeline has already established the PDF-first foundation: page extraction, page Markdown, stable node IDs, reference extraction, validation, geometry snippets, and PDF.js-ready review artifacts. That work should remain **Stage 1**.

This plan defines a separate **Stage 2 LLM parsing package**. Stage 2 consumes Stage 1 outputs, especially page records, geometry snippets, bounding boxes, baseline node metadata, references, and issues. It uses Google ADK with a customized LiteLLM endpoint to produce a cleaner LLM-derived legal parse while keeping deterministic Stage 1 as the physical extraction, provenance, and baseline validation layer.

The design borrows directly from `references/playground-GoogleADK/`: a deterministic baseline feeds an ADK LLM judge/parser, and deterministic assembly writes final structured outputs. For this project, the pattern becomes:

```text
Stage 1 deterministic parse + geometry -> Stage 2 ADK/LiteLLM region parser -> deterministic assembly, validation, and comparison
```

## 2. Design Position

### 2.1. Stage 1 Remains The Evidence Layer

Stage 1 remains responsible for:

- Reading `data/original/EU-2026-06-16.pdf` as the authoritative source.
- Producing page JSON and Markdown artifacts for all 895 pages.
- Producing geometry snippets in `output/snippets.jsonl`.
- Producing baseline `nodes.jsonl`, `references.jsonl`, `issues.jsonl`, and `validation-summary.json`.
- Preserving page numbers, bboxes, text blocks, page artifact paths, and source checksums.
- Running deterministic validation and issue generation.
- Providing PDF.js viewer anchors.

Stage 1 is not discarded. It gives Stage 2 the physical source anchors, baseline legal structure, and comparison target needed to keep LLM output auditable.

### 2.2. Stage 2 Is A Separate Package

Stage 2 should live behind a distinct package boundary, not inside the Stage 1 parser core.

Recommended package boundary:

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

Recommended tests:

```text
tests/llm/
    test_config.py
    test_stage1_loader.py
    test_input_builder.py
    test_schemas.py
    test_cache.py
    test_adk_runtime_mock.py
    test_merge.py
    test_validation.py
```

Stage 1 modules should not import Google ADK or LiteLLM. Stage 2 may import Stage 1 schema/io helpers where that avoids duplication, but runtime dependencies should stay one-way.

### 2.3. Candidate Output Is Separate Until Promotion

During development, Stage 2 writes candidate output trees:

```text
output-llm-prototype/
output-llm-full/
output-comparison/
```

Promotion into canonical `output/` must be explicit, deterministic, and reviewable. Stage 2 should not overwrite Stage 1 outputs during normal development runs.

## 3. Reference Implementation Lessons

The added playground project provides concrete implementation patterns worth reusing.

### 3.1. Dependencies And Runtime Shape

The playground uses:

- `google-adk>=1.27.1`
- `litellm==1.82.2`
- `dotenv>=0.9.9` with `from dotenv import load_dotenv`
- ADK `LlmAgent`
- ADK `Runner`
- ADK `InMemorySessionService`
- `google.genai.types.UserContent` and `types.Part`
- `LiteLlm(model=..., base_url=..., api_key=...)` in code

Current ADK docs also show `LiteLlm(..., api_base=...)` for custom endpoints. The implementation must verify which parameter is accepted by the installed versions. The plan should support both names through a thin project-local factory, but it should record the actual working parameter in `DR04-google-adk-custom-litellm-runtime.md`.

### 3.2. Pipeline Pattern

The playground refactor decision uses:

```text
rule-based -> LLM-as-judge -> assembly
```

For this project, adapt that pattern as:

```text
Stage 1 deterministic baseline -> LLM bounded-region parser/judge -> deterministic Stage 2 assembly
```

This is safer than an LLM-only parser because the model receives a deterministic baseline and the assembly layer can compare, validate, and issue conflicts.

### 3.3. Runner Pattern

The playground's `manager_agents.py` provides a concrete runner shape:

- Create an `InMemorySessionService` per attempt.
- Create a session with stable `app_name`, `user_id`, `session_id`, and state variables.
- Create a `Runner` with the agent and session service.
- Call `runner.run_async(...)` and consume events until `event.is_final_response()`.
- Capture function calls and responses for verbose debugging when needed.
- Retry timeout, network, rate-limit, and server errors with exponential backoff.
- Parse JSON output while tolerating Markdown code fences.

Stage 2 should implement the same core pattern, with stricter persistence around raw model output, parsed payloads, schema status, retries, and cache keys.

### 3.4. Structured Output Decision

ADK supports `output_schema` for structured output, but current docs note that tool use and `output_schema` are separate paths. For Stage 2 bounded-region parsing, the first implementation should prefer a no-tool `LlmAgent` with `output_schema` where the custom LiteLLM endpoint supports it.

If the endpoint or ADK wrapper does not honor `output_schema`, fall back to the playground pattern:

- Put the exact JSON schema in the prompt.
- Require JSON-only output.
- Strip Markdown fences if present.
- Validate with Pydantic before merge.
- Record schema failures as `llm-issues.jsonl` entries.

### 3.5. Checkpoint And Resume Pattern

The playground runner checks for existing stage outputs and supports `--resume`. Stage 2 should use the same idea, but at region-call granularity:

- `llm-inputs.jsonl` is the work queue.
- `llm-responses.jsonl` is the response checkpoint index.
- Raw response JSON files live under the configured cache directory.
- A resumed run skips inputs with valid cached responses for the same input hash, model, prompt ID, schema ID, and input mode.
- Corrupt cache records are reported and re-run, not silently trusted.

## 4. Selected LLM Runtime

Use **Google ADK with a customized LiteLLM endpoint**.

This is no longer a framework-selection track. The implementation should still probe endpoint capabilities and confirm parameter names, but the selected runtime is:

- Google ADK for agent packaging, runner/session management, state passing, future evaluation flows, and optional tool orchestration.
- LiteLLM through ADK's `LiteLlm` wrapper for custom endpoint access.
- A project-local runtime adapter so parser logic does not depend directly on ADK internals.

Representative agent factory:

```python
from google.adk.agents import LlmAgent
from google.adk.models.lite_llm import LiteLlm
from google.genai import types


def create_model(settings: LlmSettings) -> LiteLlm:
    kwargs = {
        "model": settings.model,
        "api_key": settings.api_key,
    }
    if settings.endpoint_parameter == "api_base":
        kwargs["api_base"] = settings.api_base
    else:
        kwargs["base_url"] = settings.api_base
    return LiteLlm(**kwargs)


def create_region_parser_agent(settings: LlmSettings) -> LlmAgent:
    return LlmAgent(
        name="frtb_region_parser",
        model=create_model(settings),
        instruction=build_region_parser_instruction(),
        generate_content_config=types.GenerateContentConfig(temperature=0.0),
        output_key="region_parse_result",
    )
```

If `output_schema` works with the endpoint, `create_region_parser_agent` should use it. If not, the adapter should validate the returned JSON externally.

## 5. Configuration

Stage 2 configuration must load from `.env` and environment variables. No keys should be committed.

Recommended `.env.example` entries:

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

Default concurrency is intentionally `1` because the target API has tight concurrency limits. Any higher value should be explicit and recorded in `llm-run.json`.

Input mode is configurable because endpoint capability may differ across models:

- `pdf_snippet`: cropped PDF region when file input is supported.
- `page_pdf_with_bbox`: full PDF page plus bbox instructions.
- `image_crop`: rendered crop plus bbox metadata.
- `text_with_bbox`: Stage 1 text blocks plus bbox metadata.
- `hybrid`: image crop plus Stage 1 text and geometry metadata.

## 6. Stage 2 Inputs

Stage 2 treats Stage 1 output as its input API.

Required inputs:

- `output/document.json`
- `output/pages/page-NNNN.json`
- `output/pages/page-NNNN.md`
- `output/snippets.jsonl`
- `output/nodes.jsonl`
- `output/references.jsonl`
- `output/issues.jsonl`
- `output/validation-summary.json`

Stage 2 should not require the EUR-Lex HTML reference for normal parsing. The PDF and Stage 1 PDF-derived artifacts remain authoritative.

## 7. Stage 2 Outputs

Recommended candidate output tree:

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

`formula-enrichments.jsonl` should not remain the center of the Stage 2 design. Stage 2 formulas and tables should be first-class candidate records with source snippet provenance. A later promotion step can transform them into canonical `output/` contracts if that is the chosen path.

## 8. Core Data Model

### 8.1. LLM Input Record

Each model call should have an auditable input record:

```json
{
  "id": "llm-input:page-0012:snippet-0004:v1",
  "document_id": "eu:575-2013:2026-06-26",
  "stage1_run_id": "...",
  "source_snippet_ids": ["snippet:node:..."],
  "page_numbers": [12],
  "bboxes": [[72.1, 144.5, 510.2, 231.8]],
  "input_mode": "image_crop",
  "input_asset_paths": ["output-llm-prototype/assets/inputs/page-0012-region-0004.png"],
  "stage1_context": {
    "node_id_hint": "eu:575-2013:2026-06-26:article-18",
    "node_type_hint": "article",
    "heading_hint": "Methods of prudential consolidation"
  },
  "prompt_template_id": "bounded-region-parser-v1",
  "schema_id": "llm-region-parse-v1",
  "input_sha256": "..."
}
```

### 8.2. LLM Response Record

Each model response should have a response checkpoint record:

```json
{
  "id": "llm-response:page-0012:snippet-0004:v1",
  "input_id": "llm-input:page-0012:snippet-0004:v1",
  "model": "openai/your-model-name",
  "provider": "custom-litellm",
  "created_at": "2026-05-28T15:59:24-04:00",
  "raw_response_path": "output-llm-cache/raw-responses/....json",
  "status": "valid",
  "attempt_count": 1,
  "usage": {
    "input_tokens": 0,
    "output_tokens": 0
  },
  "latency_ms": 0,
  "issues": []
}
```

### 8.3. Region Parse Payload

The LLM should return strict JSON matching a Pydantic schema:

```json
{
  "region_kind": "legal_text",
  "visible_text": "...",
  "clean_text": "...",
  "structure": [
    {
      "type": "article",
      "label": "Article 18",
      "number": "18",
      "heading": "Methods of prudential consolidation",
      "local_text_span": [0, 48],
      "confidence": 0.96
    }
  ],
  "references": [
    {
      "source_text": "Section 1 of this Chapter",
      "reference_type": "section",
      "local_text_span": [120, 145],
      "target_hint": "Section 1 of current chapter",
      "confidence": 0.84
    }
  ],
  "formulas": [],
  "tables": [],
  "footnotes": [],
  "quality": {
    "confidence": 0.91,
    "missing_or_uncertain_text": false,
    "notes": []
  }
}
```

Canonical legal IDs are assigned by deterministic code, not by the model.

## 9. Prompting Strategy

Each call should include:

- Bounded source representation from the configured input mode.
- Page number and bbox metadata.
- Source snippet IDs.
- Stage 1 node, heading, and reference hints when useful.
- Nearby snippet context when deterministic grouping requires it.
- Exact schema text or ADK `output_schema`.
- Rules forbidding content not visible in the supplied source region.

Prompt rules:

- Extract only text, formulas, tables, references, and footnotes visible in the supplied source region.
- Do not infer missing legal text.
- Preserve exact legal labels such as `Article 18`, `1.`, `(a)`, `SECTION 2`, and `Sub-Section 1`.
- Return inline reference text exactly as shown.
- Mark uncertainty explicitly.
- Keep formulas in both source text and normalized notation when possible.
- Preserve table row and column content, including empty cells and footnotes.
- Return valid JSON only.

## 10. Merge Strategy

Stage 2 output is local before merge. Deterministic code must assemble the final candidate legal tree.

Node merge rules:

- Use LLM structure records as candidate legal boundaries.
- Use Stage 1 node IDs and hierarchy as hints, not forced truth.
- Assign any promoted canonical IDs in deterministic code.
- Preserve source snippet IDs, page spans, input IDs, and response IDs on every candidate node.
- Create issues for conflicts between Stage 1 hierarchy and Stage 2 structure.

Text merge rules:

- Merge `clean_text` in document order according to source snippet order and hierarchy context.
- Keep `visible_text` for source-fidelity comparison.
- Compare `visible_text` and `clean_text` against Stage 1 raw extraction where feasible.
- Create issues for missing, duplicated, or materially divergent text.

Reference merge rules:

- The LLM extracts mention candidates with exact `source_text` and local spans.
- Deterministic code resolves references after Stage 2 node inventory construction.
- LLM target hints may affect scoring but cannot create resolved links by themselves.
- Ambiguous and unresolved references remain in `llm-references.jsonl` and `llm-issues.jsonl`.

Formula and table merge rules:

- Formula output becomes `llm-formulas.jsonl` with source text, normalized expression, variable definitions, confidence, and snippet provenance.
- Table output becomes `llm-tables.jsonl` with headers, rows, notes, confidence, and snippet provenance.
- Annex IV correlation rows can be derived from `llm-tables.jsonl` during promotion or comparison.
- Low-confidence records create review issues instead of being silently dropped.

## 11. Validation And Comparison

Stage 2 validation should include:

- Stage 1 input presence and checksum capture.
- JSON/JSONL parseability.
- LLM input traceability.
- Response schema validity.
- Cache integrity.
- Candidate node ID uniqueness and parent-child consistency.
- Provenance and snippet coverage.
- Reference target integrity.
- Formula/table source provenance.
- Cost, latency, retry, and failure metrics.
- Replayability from cache.

Comparison against Stage 1 should include:

- Node count by type.
- Reference count by status and type.
- Issue count by severity and type.
- Formula/table/correlation coverage.
- Selected page text divergence.
- Known spot checks including Article 18, display-spaced sections, formula pages, dense reference pages, and Annex IV tables.

## 12. Command Surface

Proposed commands:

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

Requirements:

- Commands use `uv run` in project workflows.
- Commands support prototype pages before full-document runs.
- `run-regions` and `run-all` support resume from response checkpoints.
- Merge fails on schema-invalid model outputs unless an explicit issue-preserving override is provided.
- Runtime probe does not require a full-document run.
- Full-document runs default to concurrency `1`.

## 13. Risks And Mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Endpoint cannot accept cropped PDF snippets | Preferred input design may not work | Support image, text, and hybrid fallback modes; record actual mode in run metadata |
| `base_url` vs `api_base` differs by installed versions | Runtime setup fails | Centralize LiteLLM factory and record verified parameter in `DR04` |
| ADK `output_schema` does not work with the endpoint | Structured output may be unreliable | Fall back to prompt schema plus Pydantic validation, as in the playground JSON parsing pattern |
| API concurrency limits cause failures | Full run becomes unreliable | Default `FRTB_LLM_CONCURRENCY=1`; make higher values opt-in |
| Model hallucinates legal text | Candidate output becomes unsafe | Strict schemas, source-support checks, Stage 1 comparison, issue generation |
| LLM output varies across runs | Validation and promotion drift | Cache responses, record model config, deterministic merge, replay mode |
| Cost becomes high on 895 pages | Full run may be impractical | Prototype first, grouped regions, selective parsing, cache, cost reporting |
| Stage 2 conflicts with Stage 1 hierarchy | Promotion could regress known-good structure | Compare outputs and require explicit promotion decision |

## 14. Recommended Next Action

Proceed with the implementation plan in `IP01-stage-2-llm-parsing-package.md`:

1. Record `DR03-stage-2-llm-parser-architecture.md`.
2. Record `DR04-google-adk-custom-litellm-runtime.md`.
3. Add Stage 2 dependencies and `.env.example` entries.
4. Build the Stage 2 package skeleton and no-network mock runtime.
5. Load Stage 1 outputs and build 5 to 10 prototype region inputs.
6. Probe ADK + custom LiteLLM with the smallest structured region parse.

## 15. Definition Of Done

This planning track is complete when:

- Stage 2 architecture and runtime decisions are recorded.
- The Stage 2 package can load Stage 1 artifacts and write run metadata.
- ADK + custom LiteLLM integration is proven or its endpoint limitations are documented.
- LLM input/output schemas are implemented and tested.
- Prototype pages can be parsed through Stage 2 and merged into candidate `llm-*` outputs.
- Stage 2 validation and Stage 1 comparison are automated.
- Full-document execution is resumable, cache-backed, cost-tracked, and concurrency-limited by default.
- A promotion decision records whether Stage 2 replaces, augments, or remains beside Stage 1.
