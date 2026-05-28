---
name: Clean Parse FRTB EU Rules Implementation Plan
description: Detailed implementation plan for parsing the consolidated EU Regulation PDF into page-level Markdown and structured JSON/JSONL artifacts.
id: 20260527-2248-clean-parse-frtb-eu-rules-ip
version: 1
status: draft
tags:
    - implementation-plan
    - legal-document-parsing
    - pdf
    - frtb
    - eu-regulation
    - cross-references
context_dependencies:
    - workspace/2026-05-27-init/plan.md
    - data/original/EU-2026-06-16.pdf
    - data/original/Consolidated TEXT_ 32013R0575 - EN - 26.06.2026.html
last_updated: 2026-05-27T22:48:48-04:00
---

# Clean Parse FRTB EU Rules Implementation Plan

## 1. Purpose

This document turns `workspace/2026-05-27-init/plan.md` into an implementation plan for building a PDF-first parsing pipeline for the consolidated EU Regulation source file at `data/original/EU-2026-06-16.pdf`.

The implementation objective is to convert the linear PDF into reviewable, query-ready, structured artifacts while preserving reliable links back to source pages. The authoritative logical output is JSON/JSONL. Page-level Markdown is a review and fallback layer.

## 2. Scope

### 2.1. In Scope

- Parse the full consolidated PDF, not only FRTB-specific sections.
- Produce page-level JSON and Markdown artifacts for every PDF page.
- Build a logical legal hierarchy with stable node identifiers.
- Extract and attach provenance metadata to each logical node.
- Extract inline references and resolve internal targets where possible.
- Detect external references and unresolved references without dropping them.
- Extract Annex IV correlation tables into a supporting dataset.
- Extract or flag high-value non-prose content such as tables, formulas, figures, footnotes, and page crops.
- Produce deterministic validation outputs and centralized issue reports.
- Keep the pipeline runnable without a database dependency.

### 2.2. Out of Scope

- Treating amendment and corrigendum markers such as `▼M8`, `▼C2`, and `►M17` as first-class legal metadata.
- Building a production interactive reader or graph visualization app in this sprint.
- Guaranteeing perfect formula OCR or perfect table structure extraction on the first pass.
- Replacing the PDF with EUR-Lex HTML/XML as the authoritative source.
- Resolving every external legal reference to an authoritative online source.
- Building a persistence layer beyond files under `output/`.

### 2.3. Design Principles

- PDF-first: the PDF is the source of truth for page provenance.
- Deterministic by default: use code and explicit rules wherever feasible.
- LLM-assisted only where it adds value: difficult page fragments, formulas, malformed tables, and review triage.
- Preserve auditability: raw extraction artifacts and issue reports should explain uncertain decisions.
- Prefer useful partial output over silent failure: ambiguous and unresolved items are recorded for review.
- Keep the first implementation small enough to validate on representative pages before full-document execution.

## 3. Target Deliverables

### 3.1. Pipeline Deliverables

- A runnable extraction pipeline that takes `data/original/EU-2026-06-16.pdf` as input.
- A prototype page-set runner for fast iteration on representative pages.
- A full-document runner that writes the final output tree.
- A deterministic validation runner that writes issue records and summary metrics.
- Versioned harness agent definitions for LLM-assisted parsing and validation passes.
- Optional helper scripts for comparing PDF extraction against the EUR-Lex HTML reference.

### 3.2. Data Deliverables

The planned output tree is:

```text
output/
    document.json
    nodes.jsonl
    references.jsonl
    correlation-tables.jsonl
    issues.jsonl
    validation-summary.json
    pages/
        page-0001.md
        page-0001.json
    assets/
        page-crops/
        tables/
        formulas/
        figures/
```

### 3.3. Documentation Deliverables

- `DR01-schema-and-id-grammar.md`: decision record for schema shape and canonical ID grammar.
- `DR02-extraction-stack.md`: decision record for PDF extraction libraries and helper tools.
- `DR03-llm-harness-agents.md`: decision record for LLM-assisted parsing and validation agent boundaries.
- `IRxx-...md`: implementation records after each completed implementation phase.
- `VR01-clean-parse-frtb-eu-rules.md`: validation record for prototype and full-document validation.
- `RR01-clean-parse-frtb-eu-rules.md`: retrospective record after sprint completion.

## 4. Repository Layout Plan

The project currently contains source data and sprint planning files. The implementation should add a small, explicit project structure:

```text
.
    data/
        original/
            EU-2026-06-16.pdf
            Consolidated TEXT_ 32013R0575 - EN - 26.06.2026.html
    output/
        ... generated artifacts, git treatment to be decided ...
    src/
        clean_parse_frtb/
            __init__.py
            cli.py
            config.py
            extraction/
            markdown/
            hierarchy/
            references/
            entities/
            validation/
            io/
    agents/
        llm-parse-repair.md
        llm-validation-review.md
    tests/
        fixtures/
        test_*.py
    workspace/
        2026-05-27-init/
            plan.md
            IP01-clean-parse-frtb-eu-rules.md
```

Implementation may adjust the exact Python package name if the final project tooling requires it, but the module boundaries should stay recognizable.

## 5. Key Data Contracts

### 5.1. Document Record: `document.json`

Purpose: one manifest for the source document, schema versions, extraction settings, output inventory, and validation summary.

Required fields:

- `schema_version`: semantic version for the output schema.
- `document_id`: stable document identifier, for example `eu:575-2013:2026-06-26`.
- `source_pdf`: path, file size, checksum, page count, and extraction timestamp.
- `supporting_sources`: optional HTML/XML reference source metadata.
- `pipeline`: tool versions, command arguments, and run timestamp.
- `outputs`: paths to generated output files.
- `counts`: page, node, reference, issue, table, formula, and footnote counts.
- `validation`: summary status and validation metric references.

Acceptance criteria:

- `document.json` can be loaded as JSON.
- It includes enough metadata to reproduce the run inputs and understand the output schema.
- It references every top-level output file produced by the pipeline.

### 5.2. Page Record: `pages/page-NNNN.json`

Purpose: preserve physical extraction details before logical parsing.

Required fields:

- `page_index`: zero-based page index.
- `page_number`: one-based physical page number.
- `page_label`: visible or derived page label when available.
- `width`, `height`: page dimensions.
- `rotation`: page rotation.
- `text_blocks`: ordered text blocks with text, bbox, block number, line spans, and confidence where available.
- `tables`: candidate table regions and extracted cell data where available.
- `formulas`: candidate formula regions and extracted text/LaTeX where available.
- `figures`: candidate figure regions and asset paths where available.
- `footnotes`: candidate footnote blocks where available.
- `raw_text`: page-level raw text from the primary extractor.
- `markdown_path`: corresponding page Markdown path.
- `issues`: issue IDs raised during page extraction.

Acceptance criteria:

- One page JSON exists for every PDF page.
- Every page JSON includes dimensions, page number, and ordered text blocks.
- Each detected special entity has a page-local identifier and provenance region.

### 5.3. Page Markdown: `pages/page-NNNN.md`

Purpose: readable page-level fallback and debugging artifact.

Required content:

- YAML or simple header containing page number, page label, source PDF path, and page JSON path.
- Body text in approximate reading order.
- Markdown table representation where table confidence is adequate.
- Placeholder markers for formulas, figures, uncertain tables, or unresolved layout fragments.
- Optional footnote section when footnotes are detected.

Acceptance criteria:

- One Markdown file exists for every PDF page.
- Markdown can be read without needing the JSON file.
- Special entity placeholders link back to entity IDs or asset paths.

### 5.4. Node Record: `nodes.jsonl`

Purpose: authoritative logical hierarchy records.

Required fields:

- `id`: stable canonical node ID.
- `type`: one of the supported logical types.
- `label`: human-readable label such as `Article 4`, `1.`, `(a)`, or `ANNEX IV`.
- `number`: normalized numeric or symbolic label where available.
- `heading`: title or heading text when available.
- `path`: ordered ancestor IDs.
- `parent_id`: parent node ID or null.
- `child_ids`: ordered child node IDs.
- `order`: document-order integer.
- `text_original`: extracted source text before cleanup.
- `text_clean`: normalized text for search and downstream use.
- `source`: provenance object.
- `entities`: attached formula, table, figure, or footnote references.
- `references`: inline reference IDs found in the node.
- `correlations`: correlation table entry IDs where applicable.
- `confidence`: numeric or categorical confidence signal.
- `issues`: linked issue IDs.

Supported node types:

- `document`
- `part`
- `title`
- `chapter`
- `section`
- `subsection`
- `article`
- `paragraph`
- `point`
- `subpoint`
- `annex`
- `annex_section`
- `table`
- `formula`
- `figure`
- `footnote`

Acceptance criteria:

- Every node has a unique `id`.
- Parent-child relationships are internally consistent.
- Document order can be reconstructed from `order`.
- Every non-document node has at least one provenance anchor.

### 5.5. Provenance Object

Purpose: map a logical node or extracted entity back to source pages.

Required fields:

- `pages`: list of one-based page numbers touched by the node.
- `page_spans`: page-specific spans with text block IDs, character offsets where available, and bounding boxes where available.
- `source_markdown`: page Markdown path or paths.
- `source_page_json`: page JSON path or paths.
- `extraction_method`: primary method used, such as `pymupdf_text`, `pdfplumber_table`, `llm_repair`, or `manual_review`.

Acceptance criteria:

- Multi-page nodes preserve all participating pages.
- Page spans are not required to be perfect in the first version, but missing spans must be explicit rather than omitted silently.

### 5.6. Reference Record: `references.jsonl`

Purpose: store inline references separately from nodes while also allowing nodes to point to reference IDs.

Required fields:

- `id`: stable reference ID.
- `source_node_id`: node containing the reference.
- `source_text`: exact matched reference text.
- `normalized_text`: normalized reference expression.
- `reference_type`: article, paragraph, point, section, title, annex, footnote, external act, directive, regulation, or unknown.
- `target_candidates`: candidate target IDs with scores.
- `target_id`: resolved internal target ID when status is `resolved_internal`.
- `target_external`: external legal act metadata when detected.
- `status`: `resolved_internal`, `external_unresolved`, `ambiguous`, or `unresolved`.
- `confidence`: confidence signal.
- `source`: provenance object or compact page anchor.
- `issues`: linked issue IDs.

Acceptance criteria:

- References are extracted in a second pass after node inventory generation.
- Ambiguous and unresolved references are retained.
- Internal reference resolution never creates links to nonexistent node IDs.

### 5.7. Correlation Table Record: `correlation-tables.jsonl`

Purpose: store rows from Annex IV and similar supporting correlation tables.

Required fields:

- `id`: stable correlation row ID.
- `table_id`: table identifier.
- `annex_id`: source annex node ID.
- `row_index`: row number within the parsed table.
- `current_reference`: reference in this Regulation.
- `current_node_id`: resolved internal node ID if possible.
- `legacy_reference`: external directive or regulation reference.
- `legacy_act`: normalized external act metadata.
- `source`: provenance object.
- `confidence`: confidence signal.
- `issues`: linked issue IDs.

Acceptance criteria:

- Annex IV correlation tables are parsed into row-level records.
- Rows that cannot be fully normalized are kept with issues instead of dropped.

### 5.8. Issue Record: `issues.jsonl`

Purpose: centralize review items and validation failures.

Required fields:

- `id`: stable issue ID.
- `severity`: `info`, `warning`, `error`, or `critical`.
- `type`: issue category.
- `source_page`: page number if applicable.
- `node_id`: related node if applicable.
- `entity_id`: related entity if applicable.
- `reference_id`: related reference if applicable.
- `description`: human-readable description.
- `evidence`: compact evidence object.
- `status`: `open`, `reviewed`, `accepted`, `fixed`, or `wont_fix`.

Planned issue categories:

- `page_extraction_low_confidence`
- `markdown_reconstruction_mismatch`
- `missing_provenance`
- `hierarchy_transition_uncertain`
- `duplicate_node_id`
- `unresolved_reference`
- `ambiguous_reference`
- `external_reference`
- `table_extraction_low_confidence`
- `formula_extraction_low_confidence`
- `correlation_row_unparsed`
- `validation_failure`

Acceptance criteria:

- Validation and extraction issues are written to a single file.
- Each issue has enough evidence for a reviewer to locate the problem.

## 6. Canonical ID Plan

### 6.1. Base Grammar

Use a deterministic, human-readable ID grammar:

```text
eu:575-2013:2026-06-26:<path>
```

Examples:

```text
eu:575-2013:2026-06-26:article-4
eu:575-2013:2026-06-26:article-4:paragraph-1
eu:575-2013:2026-06-26:article-4:paragraph-1:point-a
eu:575-2013:2026-06-26:annex-4:table-1:row-12
```

### 6.2. Normalization Rules

- Use lowercase type labels in IDs.
- Convert Roman numerals to Arabic numbers where the legal label is unambiguous, but preserve the original label in `label`.
- Use `point-a`, `point-b`, and `subpoint-i` style segments for lettered and Roman substructures.
- Strip punctuation from ID path segments unless needed for disambiguation.
- Do not include page numbers in canonical logical IDs.
- Add deterministic suffixes only when the source document contains repeated labels under the same parent.

### 6.3. Stability Requirements

- The same PDF and same parser version should produce the same IDs across reruns.
- IDs should not depend on incidental extraction order except for entities that have no legal label.
- If an ID rule changes, bump `schema_version` and document the migration in a decision record.

Acceptance criteria:

- ID grammar is documented before broad implementation.
- Unit tests cover representative IDs for article, paragraph, point, subpoint, annex, table, formula, and footnote nodes.

## 7. Implementation Phases

### Phase 0: Project Scaffolding and Decisions

Goal: create a minimal runnable project skeleton and finalize initial technical decisions.

Tasks:

- Create Python project metadata and source/test directories.
- Define command entry points for prototype extraction, full extraction, and validation.
- Add configuration support for source paths, output path, prototype page ranges, and extraction options.
- Create `DR01-schema-and-id-grammar.md` for schema and ID decisions.
- Create `DR02-extraction-stack.md` for PDF extraction stack decisions.
- Add minimal smoke tests for CLI import/config loading.

Expected outputs:

- Project skeleton under `src/` and `tests/`.
- Initial configuration file or documented CLI options.
- Decision records for schema/ID and extraction stack.

Acceptance criteria:

- A developer can run the package entry point and see help output.
- Tests can be run and pass for the skeleton.
- The output directory is configurable and defaults to `output/`.

Phase gate:

- Produce an implementation record summarizing scaffolding decisions and deviations before moving to Phase 1.

### Phase 1: Representative Page Selection

Goal: choose a small set of pages that exercise the parser before full-document work.

Tasks:

- Inspect the PDF and identify representative pages for plain text, hierarchy transitions, dense references, tables, formulas, footnotes, annex content, and Annex IV correlation tables.
- Record selected page numbers and rationale in a small fixture manifest.
- Include at least one page that is expected to be difficult.
- If page count or labels differ from expectations, document the discrepancy.

Expected outputs:

- `tests/fixtures/prototype-pages.json` or equivalent manifest.
- Notes in the phase implementation record listing selected page categories.

Acceptance criteria:

- Prototype pages cover at least plain text, table, formula, footnote, dense-reference, and annex/correlation-table cases.
- The selected pages can be passed to the extraction CLI without editing code.

Phase gate:

- Produce an implementation record and confirm the prototype page set is acceptable before moving to Phase 2.

### Phase 2: Page Extraction Core

Goal: extract page-level physical structures from the PDF.

Tasks:

- Implement page iteration over the full PDF and selected prototype pages.
- Extract page dimensions, rotation, labels when available, text blocks, line ordering, raw text, and bounding boxes.
- Add candidate detection for tables, formulas, figures, and footnotes.
- Store page-level extraction records as `pages/page-NNNN.json`.
- Add deterministic file naming and output cleanup rules.
- Compute simple extraction metrics per page, such as block count, raw text length, table count, formula candidate count, and warning count.

Expected outputs:

- Page JSON artifacts for prototype pages.
- Page extraction module and tests for basic record shape.

Acceptance criteria:

- Prototype page extraction completes without unhandled exceptions.
- Every selected prototype page produces a valid JSON file.
- Every page record contains dimensions, page number, raw text, and ordered text blocks.
- Candidate special entities include page-local IDs and bounding boxes when available.

Phase gate:

- Produce an implementation record with extraction metrics and known limitations before moving to Phase 3.

### Phase 3: Page Markdown Generation

Goal: generate readable page-level Markdown from page JSON artifacts.

Tasks:

- Convert ordered page text blocks into Markdown body text.
- Preserve visible headings and obvious list structure where practical.
- Render confident tables as Markdown tables or link to structured table JSON.
- Insert placeholders for uncertain tables, formulas, figures, and layout fragments.
- Add page metadata headers linking Markdown back to page JSON and source PDF.
- Add reconstruction checks comparing Markdown-derived plain text against raw page text.

Expected outputs:

- `pages/page-NNNN.md` for prototype pages.
- Markdown generation module and tests for output shape.

Acceptance criteria:

- One Markdown file is generated for every prototype page JSON.
- Markdown files are readable and include page metadata.
- Special entity placeholders are stable and traceable.
- Reconstruction mismatch warnings are captured as issues or page-level warnings.

Phase gate:

- Produce an implementation record with sample page Markdown quality notes before moving to Phase 4.

### Phase 4: Schema Models and Writers

Goal: formalize the JSON/JSONL writer layer before implementing the full logical parser.

Tasks:

- Implement schema models or typed dataclasses for document, page, node, reference, correlation row, and issue records.
- Implement JSON and JSONL writers with deterministic ordering.
- Implement checksum and run metadata capture.
- Add schema version constants and validation helpers.
- Add tests for required fields and serialization.

Expected outputs:

- Reusable writer modules for `document.json`, `nodes.jsonl`, `references.jsonl`, `correlation-tables.jsonl`, `issues.jsonl`, and `validation-summary.json`.

Acceptance criteria:

- All planned top-level output files can be written in valid JSON/JSONL format.
- Serialization tests prove required fields are present for representative records.
- JSONL output order is deterministic for a fixed input.

Phase gate:

- Produce an implementation record confirming schema coverage before moving to Phase 5.

### Phase 5: Logical Hierarchy Parser

Goal: convert page-level extraction into the legal document tree.

Tasks:

- Implement structural heading detection for Part, Title, Chapter, Section, Subsection, Article, Annex, and footnote regions.
- Implement paragraph, point, and subpoint detection within articles and annexes.
- Track parent-child context while scanning document order.
- Assign canonical IDs using the agreed grammar.
- Preserve original and cleaned text.
- Attach page provenance to every node.
- Handle nodes spanning multiple pages.
- Emit `nodes.jsonl` for prototype pages, then full document after validation.

Expected outputs:

- Logical nodes for prototype pages.
- Initial `nodes.jsonl`.
- Hierarchy parser tests covering representative legal structures.

Acceptance criteria:

- Node IDs are unique and stable across repeated prototype runs.
- Parent-child links are internally consistent.
- Article, paragraph, point, annex, and footnote nodes are represented where present in the prototype set.
- Every non-document node has source page provenance.
- Uncertain parser transitions create issues rather than silent guesses.

Phase gate:

- Produce an implementation record with node counts, hierarchy anomalies, and ID examples before moving to Phase 6.

### Phase 6: Special Entity Extraction and Repair

Goal: improve tables, formulas, figures, and footnotes beyond basic text extraction.

Tasks:

- Implement structured table extraction for confident table regions.
- Export table assets and table JSON under `output/assets/tables/`.
- Implement formula candidate extraction and confidence scoring.
- Store formula source text and LaTeX where confidence is high enough.
- Store page crops for low-confidence tables/formulas/figures when useful for review.
- Attach entity references to the relevant logical nodes.
- Add issue generation for low-confidence entities.
- Use MarkItDown or LLM-assisted repair only as a helper path, keeping deterministic extraction as the baseline.

Expected outputs:

- Structured table records and assets for prototype pages.
- Formula records or review issues for prototype formula pages.
- Entity attachments in `nodes.jsonl`.

Acceptance criteria:

- Tables and formulas are not lost even when structure confidence is low.
- Low-confidence entities create issue records with page and crop references where possible.
- Entity IDs are stable within a fixed run.

Phase gate:

- Produce an implementation record with entity extraction examples and failure modes before moving to Phase 7.

### Phase 7: Annex IV Correlation Tables

Goal: parse Annex IV correlation tables into a supporting reference dataset.

Tasks:

- Locate Annex IV pages and table regions.
- Extract row-level correlation data.
- Normalize current Regulation references and legacy directive/regulation references.
- Resolve current references to internal node IDs where possible.
- Write `correlation-tables.jsonl`.
- Attach related correlation IDs to internal nodes where applicable.
- Add issues for unparsed rows and unresolved current references.

Expected outputs:

- `correlation-tables.jsonl` for prototype Annex IV pages and eventually the full Annex IV table.
- Correlation links attached to relevant nodes.

Acceptance criteria:

- Correlation rows are represented individually.
- Current references are resolved internally where possible.
- Legacy references are retained even when external resolution is not available.
- Unparsed or ambiguous rows are visible in `issues.jsonl`.

Phase gate:

- Produce an implementation record with row counts, unresolved row examples, and known table extraction limits before moving to Phase 8.

### Phase 8: Inline Reference Extraction and Resolution

Goal: extract inline legal references and resolve internal targets against the node inventory.

Tasks:

- Implement reference pattern extraction for articles, paragraphs, points, sections, titles, annexes, footnotes, regulations, directives, and external legal acts.
- Normalize relative references such as `this Article`, `paragraph 1`, and `point (a)` using source node context.
- Build a node lookup index by type, number, label, and path.
- Resolve internal references using deterministic rules and confidence scoring.
- Mark external-only references as `external_unresolved`.
- Mark multiple plausible internal targets as `ambiguous`.
- Mark failed matches as `unresolved`.
- Write `references.jsonl` and attach reference IDs to source nodes.

Expected outputs:

- `references.jsonl` for prototype pages and eventually full document.
- Reference IDs attached to nodes.
- Issue records for ambiguous and unresolved references.

Acceptance criteria:

- Internal references never point to nonexistent nodes.
- The resolver records status for every extracted reference.
- Ambiguous and unresolved references are retained for review.
- Reference status counts are included in validation output.

Phase gate:

- Produce an implementation record with reference counts by status and representative examples before moving to Phase 9.

### Phase 9: Deterministic Validation

Goal: validate completeness, consistency, and review readiness.

Tasks:

- Validate page coverage against PDF page count.
- Validate JSON and JSONL parseability.
- Validate uniqueness and stability of node IDs.
- Validate parent-child consistency.
- Validate every non-document node has provenance.
- Validate article and annex count sanity against detected headings.
- Validate reference targets and status distribution.
- Validate correlation table row coverage.
- Validate table and formula issue coverage.
- Generate `validation-summary.json`.
- Generate or update `issues.jsonl` with validation findings.

Expected outputs:

- Validation module and tests.
- `validation-summary.json`.
- Updated `issues.jsonl`.

Acceptance criteria:

- Validation can run independently after extraction.
- Validation produces a machine-readable summary.
- Critical failures are clearly separated from warnings.
- Known incomplete items are explicit issues, not hidden failures.

Phase gate:

- Produce a validation-oriented implementation record or draft validation record before moving to Phase 10.

### Phase 10: Harness Agent Definitions and Assisted Passes

Goal: develop the LLM-assisted parsing and validation agent definitions as delivery artifacts before using them for actual review passes.

Tasks:

- Define the boundaries between deterministic code and harness-run LLM agents.
- Create versioned agent instruction files for parse repair and validation review.
- Specify structured input contracts for page JSON, page Markdown, node records, reference records, issue records, and selected PDF page context.
- Specify structured output contracts for repair suggestions, validation findings, confidence scores, and issue updates.
- Ensure agent outputs never directly overwrite canonical JSON/JSONL without deterministic merge or review logic.
- Add a runner or documented harness invocation pattern that feeds selected pages or issue clusters to the agents.
- Test the agent definitions on prototype pages and known issue examples.
- Record the agent boundary and output contract in `DR03-llm-harness-agents.md`.

Expected outputs:

- Versioned parse-repair agent definition.
- Versioned validation-review agent definition.
- Structured output schema or examples for agent results.
- Prototype assisted-pass outputs for selected pages or issue clusters.
- `DR03-llm-harness-agents.md`.

Acceptance criteria:

- Agent definitions are stored in the repo and can be invoked from the harness with explicit inputs.
- Agent outputs include source page anchors, confidence, and proposed issue records when uncertain.
- The plan supports two or more passes: deterministic extraction first, agent-assisted review/repair second, and optional follow-up passes after deterministic merges.
- Canonical hierarchy, IDs, table structure, formula fidelity, and reference resolution remain controlled by code or reviewed merge logic, not opaque agent output.

Phase gate:

- Produce an implementation record with agent inputs, outputs, sample results, and merge boundaries before moving to Phase 11.

### Phase 11: Full-Document Run and Tuning

Goal: run the pipeline on the complete PDF and tune only where validation evidence justifies it.

Tasks:

- Run extraction for all pages.
- Generate all page JSON and Markdown files.
- Generate full `nodes.jsonl`, `references.jsonl`, `correlation-tables.jsonl`, `issues.jsonl`, `document.json`, and `validation-summary.json`.
- Run harness-agent assisted parsing or validation passes against selected issue clusters where deterministic checks identify uncertainty.
- Review validation failures and high-severity issue clusters.
- Tune extraction rules for repeated error patterns.
- Re-run full extraction after rule changes.
- Preserve before/after validation metrics in the validation record.

Expected outputs:

- Complete output tree under `output/`.
- Validation record with full-document results.

Acceptance criteria:

- Every PDF page has a page JSON and page Markdown artifact.
- Top-level JSON/JSONL files are present and parseable.
- Node hierarchy has no duplicate IDs and no broken parent-child links.
- Every non-document node has page provenance or a validation issue explaining the gap.
- Reference extraction produces status counts and issue records for unresolved cases.
- Annex IV correlation rows are parsed or represented as issues.
- Harness-agent pass outputs are captured as review artifacts and merged only through documented rules.

Phase gate:

- Produce `VR01-clean-parse-frtb-eu-rules.md` before sprint closure.

### Phase 12: Review Packaging and Retrospective

Goal: leave the sprint in a usable state for downstream application work.

Tasks:

- Summarize generated outputs and how to run the pipeline.
- Summarize known limitations and review queues.
- Confirm whether generated output should be committed, ignored, or archived.
- Create `RR01-clean-parse-frtb-eu-rules.md`.
- Move the completed sprint folder from `workspace/` to `dev-docs/` when complete.

Expected outputs:

- Retrospective record.
- Finalized validation record.
- Clear handoff notes for interactive reader and visualization work.

Acceptance criteria:

- A future agent or developer can understand how the output was produced.
- Known limitations are explicit.
- Next application-layer work has a stable data contract to consume.

## 8. Validation Matrix

| Area | Check | Failure Severity | Output Location |
| --- | --- | --- | --- |
| Page coverage | PDF page count equals page JSON count and Markdown count | critical | `validation-summary.json`, `issues.jsonl` |
| JSON validity | All JSON and JSONL files parse cleanly | critical | `validation-summary.json` |
| Node IDs | Node IDs are unique | critical | `issues.jsonl` |
| Node stability | Repeated run on same input produces same IDs | error | `validation-summary.json` |
| Hierarchy | Parent IDs exist and child links are reciprocal | critical | `issues.jsonl` |
| Provenance | Every non-document node has source page metadata | error | `issues.jsonl` |
| Article coverage | Detected article headings align with article nodes | warning/error depending on gap | `validation-summary.json` |
| Annex coverage | Detected annex headings align with annex nodes | warning/error depending on gap | `validation-summary.json` |
| Markdown reconstruction | Markdown text sufficiently matches page raw text | warning | `issues.jsonl` |
| Table coverage | Candidate table regions are extracted or flagged | warning | `issues.jsonl` |
| Formula coverage | Candidate formulas are extracted or flagged | warning | `issues.jsonl` |
| Reference targets | Resolved internal references point to existing nodes | critical | `issues.jsonl` |
| Reference review | Ambiguous and unresolved references are counted | info/warning | `validation-summary.json` |
| Correlation rows | Annex IV rows are parsed or flagged | warning | `issues.jsonl` |

## 9. Testing Plan

### 9.1. Unit Tests

- Canonical ID normalization.
- JSON/JSONL serialization.
- Page record shape validation.
- Heading detection patterns.
- Paragraph, point, and subpoint parsing patterns.
- Reference pattern extraction.
- Reference resolution against synthetic node inventories.
- Issue record generation.

### 9.2. Fixture Tests

- Prototype page extraction writes expected files.
- Prototype page Markdown generation writes readable Markdown.
- Representative legal hierarchy snippets produce expected parent-child structures.
- Representative Annex IV table rows produce correlation records.
- Representative ambiguous references produce `ambiguous` status.
- Representative external references produce `external_unresolved` status.

### 9.3. Integration Tests

- Run prototype pipeline from PDF pages to output tree.
- Run validation on prototype output.
- Confirm all output files are parseable.
- Confirm `document.json` references generated artifacts.

### 9.4. Full-Document Validation

Full-document validation is not expected to be a small unit test. It should be a separately runnable command that writes a validation record and summary metrics.

Minimum metrics to record:

- PDF page count.
- Page JSON count.
- Page Markdown count.
- Node count by type.
- Reference count by status and type.
- Issue count by severity and type.
- Table count and low-confidence table count.
- Formula count and low-confidence formula count.
- Correlation table row count and unresolved row count.

## 10. Review Workflow

The pipeline should produce a review queue through `issues.jsonl`. Review should prioritize:

1. Critical validation failures that make the output structurally unsafe.
2. Missing provenance for logical nodes.
3. Hierarchy parser uncertainty around article, paragraph, and annex boundaries.
4. Low-confidence formulas and complex tables.
5. Ambiguous internal references.
6. Unresolved references.
7. External references that may need normalization later.

Issue review should not block useful structured output unless the issue is critical. The goal is to make uncertainty visible and traceable.

## 11. Risks and Mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| PDF text extraction order is inconsistent | Logical parser may attach text to wrong nodes | Use block coordinates, prototype difficult pages, and reconstruction checks |
| Tables are fragmented or merged incorrectly | Correlation data and numeric content may be unreliable | Keep raw table regions, page crops, confidence scores, and issue records |
| Formulas are extracted as broken text | Downstream readers may show incorrect formulas | Use formula confidence thresholds and retain crops for review |
| Legal hierarchy has edge cases | Node tree may miss or misplace clauses | Use explicit transition rules, issue uncertain transitions, and validate counts |
| Cross-reference language is varied | Some references remain unresolved | Two-pass resolver, status fields, and review queue |
| HTML reference diverges from PDF | Validation may create false confidence | Treat HTML as supporting context only, not authoritative output |
| Full-document run is slow | Iteration becomes expensive | Keep prototype runner and cache intermediate page extraction if useful |
| Output schema changes during implementation | Downstream artifacts become inconsistent | Version schema and record decisions in DRs |

## 12. Open Decisions

These decisions should be resolved in early implementation records or decision records:

- Which PDF library should be the primary extractor: PyMuPDF, pdfplumber, PDFMiner, or a combination?
- Should generated `output/` artifacts be committed, ignored, or stored separately?
- What confidence scale should be used: numeric `0.0` to `1.0`, categorical values, or both?
- How much of the EUR-Lex HTML should be used for validation before it risks overriding the PDF-first design?
- Should page crops be generated for all special entities or only low-confidence entities?
- What exact page set should be used for the prototype fixture manifest?

## 13. Definition of Done

The sprint is complete when:

- The pipeline can run against `data/original/EU-2026-06-16.pdf`.
- LLM-assisted parse-repair and validation-review agent definitions exist as versioned repo artifacts.
- `output/document.json` exists and describes the run.
- Every PDF page has `pages/page-NNNN.json` and `pages/page-NNNN.md`.
- `nodes.jsonl`, `references.jsonl`, `correlation-tables.jsonl`, and `issues.jsonl` are produced.
- Deterministic validation runs and writes `validation-summary.json`.
- Critical validation failures are either fixed or explicitly documented as blockers.
- Known limitations are captured in `VR01-clean-parse-frtb-eu-rules.md`.
- A retrospective record exists before moving sprint documents from `workspace/` to `dev-docs/`.

## 14. Initial Command Surface

The exact CLI names may change during scaffolding, but the implementation should support these actions:

```text
clean-parse-frtb inspect-source --pdf data/original/EU-2026-06-16.pdf
clean-parse-frtb extract-pages --pdf data/original/EU-2026-06-16.pdf --pages prototype --output output/
clean-parse-frtb build-markdown --input output/pages --output output/pages
clean-parse-frtb build-nodes --input output/pages --output output/nodes.jsonl
clean-parse-frtb build-correlations --input output/pages --nodes output/nodes.jsonl --output output/correlation-tables.jsonl
clean-parse-frtb build-references --nodes output/nodes.jsonl --output output/references.jsonl
clean-parse-frtb validate --output output/
clean-parse-frtb prepare-agent-inputs --output output/ --issues output/issues.jsonl --target selected
clean-parse-frtb merge-agent-results --output output/ --agent-results output/agent-results/
clean-parse-frtb run-all --pdf data/original/EU-2026-06-16.pdf --output output/
```

Acceptance criteria for CLI design:

- Commands can run on prototype pages without processing the full document.
- Commands can run independently where inputs already exist.
- `run-all` produces the full output tree.
- Agent input preparation and result merge commands are explicit; harness execution itself remains outside core parser logic.
- Commands fail with actionable messages when required inputs are missing.

## 15. Downstream Application Readiness

The parsing pipeline should prepare for, but not implement, two later application tracks:

- Interactive reader: needs stable node IDs, hierarchy paths, page anchors, inline references, preview text, and search-friendly `text_clean`.
- Visualization tool: needs parent-child links, reference graph edges, node types, labels, and resolved/ambiguous reference statuses.

To keep these applications feasible, the implementation must avoid burying structure in page Markdown. The JSON/JSONL records are the contract.
