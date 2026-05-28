---
name: Clean Parse FRTB EU Rules Validation Record
description: Validation record for the dev-version parser and full-document test parse.
id: 20260528-0118-clean-parse-frtb-validation
version: 1
status: draft
tags:
    - validation-record
    - dev-parse
    - pdf
context_dependencies:
    - workspace/2026-05-27-init/IP01-clean-parse-frtb-eu-rules.md
    - output/validation-summary.json
    - output/document.json
last_updated: 2026-05-28T01:18:04-04:00
---

# Clean Parse FRTB EU Rules Validation Record

## Scope

This validates the dev-version code and agent-definition delivery. The generated `output/` data is a testing artifact, not the finalized multi-pass parse.

## Commands Run

```text
uv run ruff check .
uv run pytest
uv run clean-parse-frtb run-all --pages all --clean
uv run clean-parse-frtb prepare-agent-inputs --output output --issues output/issues.jsonl --target selected
```

## Results

- Lint: passed.
- Tests: 7 passed.
- Full dev parse: 895 PDF pages extracted.
- Page coverage: passed, 895 page JSON files and 895 page Markdown files.
- JSON/JSONL parseability: passed for nodes, references, correlation tables, and issues.
- Unique node IDs: passed.
- Parent-child consistency: passed.
- Provenance coverage: passed.
- Reference target integrity: passed.
- Validation status: warning.

## Dev Parse Metrics

- Nodes: 6,808.
- References: 8,539.
- Correlation rows: 13.
- Issues: 8,672.
- Reference statuses: 3,167 resolved internal, 3,739 ambiguous, 998 unresolved, 635 external unresolved.

## Known Limitations

- This is a deterministic first-pass parse; high issue counts are expected.
- Formula and table extraction are candidate-based and intentionally conservative.
- Ambiguous and unresolved references remain queued for later multi-pass review.
- Harness agent tasks were prepared but not executed in this stage.
