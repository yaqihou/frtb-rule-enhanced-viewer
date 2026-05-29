# AGENTS.md

## Project State

- This repo is pre-implementation; the source of truth is `workspace/2026-05-27-init/plan.md` and `workspace/2026-05-27-init/IP01-clean-parse-frtb-eu-rules.md`.
- There is no current `README`, `pyproject.toml`, CI, or package manifest; do not assume commands exist until you create or verify them.
- Primary input is `data/original/EU-2026-06-16.pdf`.
- The EUR-Lex HTML file under `data/original/` is a reference source only; the PDF remains authoritative because page provenance is required.

## Python Tooling

- Use `uv` for all Python work: project creation, dependency management, test execution, scripts, and CLI runs.
- Do not introduce raw `pip`, `python -m pip`, Poetry, Conda, or ad hoc virtualenv instructions.
- When no project metadata exists yet, bootstrap with `uv` and commit to `pyproject.toml` plus `uv.lock` as the Python source of truth.

## Implementation Direction

- Build a PDF-first pipeline that emits page-level Markdown for review and JSON/JSONL as the authoritative data layer.
- Expected output files are `output/document.json`, `output/nodes.jsonl`, `output/references.jsonl`, `output/formula-enrichments.jsonl`, `output/correlation-tables.jsonl`, `output/issues.jsonl`, `output/validation-summary.json`, `output/pages/page-NNNN.json`, and `output/pages/page-NNNN.md`.
- Preserve provenance on every logical node: page number, page artifact paths, and bounding boxes or spans where available.
- Treat amendment/corrigendum markers such as `▼M8`, `▼C2`, and `►M17` as extraction artifacts, not first-class legal metadata.
- Convert ad hoc review findings into durable parser logic, validation checks, agent task inputs, or repo instructions before relying on them in a production run.
- Keep LLM/manual formula repairs in `formula-enrichments.jsonl` as an overlay with provenance; do not overwrite raw PDF-extracted node/page text.

## Sprint Workflow

- Active work lives under `workspace/<YYYY-MM-DD>-<summary>/`; completed sprint documents move to `dev-docs/`.
- Follow the planned lifecycle from the IP: decisions, phase implementation records, validation record, retrospective.
- Do not proceed between major implementation phases without writing the relevant `IRxx-...md` checkpoint unless the user explicitly waives the gate.
- Record schema and ID grammar decisions in `DR01-schema-and-id-grammar.md`; record extraction-stack decisions in `DR02-extraction-stack.md`.

## Data Model Constraints

- Canonical IDs should be deterministic, human-readable, stable across reruns, and should not include page numbers.
- Reference extraction is two-pass: build the node inventory first, then resolve inline references against it.
- Keep unresolved, ambiguous, and external references in `references.jsonl` and `issues.jsonl`; never silently drop them.
- Annex IV correlation tables are supporting reference data and should be parsed into `correlation-tables.jsonl` without replacing inline reference extraction.

## Validation

- Validate page coverage, JSON/JSONL parseability, unique node IDs, parent-child consistency, provenance coverage, reference target integrity, and Annex IV row coverage.
- Generate centralized issues for low-confidence formulas, malformed tables, poor page reconstruction, uncertain hierarchy transitions, ambiguous references, and unresolved references.
- Full-document validation should write `validation-summary.json` and a `VR01-clean-parse-frtb-eu-rules.md` record.
