---
name: Clean Parse FRTB EU Rules Retrospective Record
description: Retrospective for the code and agent-definition delivery stage.
id: 20260528-0118-clean-parse-frtb-retrospective
version: 1
status: draft
tags:
    - retrospective-record
    - dev-parse
context_dependencies:
    - workspace/2026-05-27-init/IP01-clean-parse-frtb-eu-rules.md
    - workspace/2026-05-27-init/VR01-clean-parse-frtb-eu-rules.md
last_updated: 2026-05-28T01:18:04-04:00
---

# Clean Parse FRTB EU Rules Retrospective Record

## Outcome

The repo now has a uv-managed Python package, deterministic dev parser, validation pipeline, repo-local harness agent definitions, tests, and a full-document dev parse for testing.

## What Worked

- PyMuPDF provided enough page text and bounding-box provenance for a working first pass.
- JSON/JSONL outputs validate structurally across the full 895-page PDF.
- Agent input preparation gives a concrete bridge from deterministic issues to later harness-run review.

## What To Carry Forward

- Keep final parsing as a separate multi-pass run.
- Use issue clusters to drive targeted parser improvements instead of broad rewrites.
- Treat the current table/formula extraction as review queue generation, not final fidelity extraction.

## Next Work

- Execute selected harness-agent review tasks.
- Improve table extraction for Annex IV and other structured tables.
- Tighten reference resolution to reduce ambiguous internal links.
- Decide whether generated `output/` artifacts should be archived outside git or committed as a sample subset.
