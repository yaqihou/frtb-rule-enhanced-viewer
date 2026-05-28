---
name: Application HTML Generators Implementation Record
description: Checkpoint for standalone interactive viewer and human review report generators.
id: 20260528-0125-application-html-generators
version: 1
status: draft
tags:
    - implementation-record
    - html
    - viewer
    - review-report
context_dependencies:
    - workspace/2026-05-27-init/plan.md
    - output/nodes.jsonl
    - output/references.jsonl
    - output/issues.jsonl
last_updated: 2026-05-28T01:25:36-04:00
---

# Application HTML Generators Implementation Record

## Completed

- Added a standalone interactive HTML viewer generator.
- Added a standalone human-in-the-loop review request report generator.
- Added CLI commands `build-viewer` and `build-review-report`.
- Added tests using synthetic parser output.
- Generated dev artifacts under `output/apps/`.

## Generated Artifacts

- `output/apps/interactive-viewer.html`
- `output/apps/review-request-report.html`

## Notes

- Both HTML files embed their data payload and do not require a web server.
- The viewer is intended for navigation and exploration of the dev parse.
- The review report is intended to prioritize issue review, not to replace the final multi-pass validation workflow.
