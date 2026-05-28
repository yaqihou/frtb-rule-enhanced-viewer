---
name: Schema and ID Grammar Decision
description: Decision record for initial dev schema and canonical ID grammar.
id: 20260528-0116-schema-and-id-grammar
version: 1
status: draft
tags:
    - decision-record
    - schema
    - ids
context_dependencies:
    - workspace/2026-05-27-init/IP01-clean-parse-frtb-eu-rules.md
last_updated: 2026-05-28T01:16:07-04:00
---

# Schema and ID Grammar Decision

## Decision

Use Pydantic models as the dev schema source for page, node, reference, correlation, issue, document, validation, and agent task/result records.

Canonical logical IDs use this base grammar:

```text
eu:575-2013:2026-06-26:<logical-path>
```

Examples:

```text
eu:575-2013:2026-06-26:article-4
eu:575-2013:2026-06-26:article-4:paragraph-1
eu:575-2013:2026-06-26:article-4:paragraph-1:point-a
```

Page numbers are excluded from canonical logical IDs. Page provenance is stored separately in `source`.

## Trade-Offs

- Pydantic gives runtime validation and JSON serialization now, without adding a database or schema registry.
- The initial parser may add deterministic suffixes for duplicate labels under one parent; those suffixes should be treated as dev-version signals to investigate.
- Entity IDs are page-local because tables and formulas often lack legal labels.
