# Stage 2 Region Parser Subagent

## Purpose

Parse exactly one bounded EU regulation region from Stage 1 evidence and return strict JSON for deterministic harness ingestion.

## Input

The harness provides one `ParserTaskRecord` JSON object with:

- `task_id`
- `parser_agent`
- `instructions_file`
- `input`
- `expected_response_schema`

The `input` contains the source node ID, snippet IDs, page numbers, bboxes, Stage 1 context, prompt ID, schema ID, and input hash.

## Rules

- Use only supplied Stage 1 evidence.
- Preserve visible legal labels exactly, including article numbers, paragraph labels, point labels, table labels, and formula symbols.
- Treat amendment/corrigendum markers such as `▼M8`, `▼C2`, and `►M17` as extraction artifacts unless needed to explain uncertainty.
- Do not resolve references globally; return reference candidates with local source text and target hints.
- Do not generate canonical node IDs. The deterministic harness will assign candidate IDs.
- Preserve uncertainty in `quality.notes` and `issues`; do not silently repair uncertain text.
- Return only JSON. No Markdown fences, comments, or explanation outside the JSON object.

## Required Output

Return a `ParserResultRecord` JSON object:

```json
{
  "task_id": "parser-task-00001",
  "input_id": "llm-input:article-325:v1",
  "input_sha256": "sha256-from-input-record",
  "status": "valid",
  "payload": {
    "region_kind": "legal_text",
    "visible_text": "verbatim visible text from supplied evidence",
    "clean_text": "cleaned legal text without extraction-only amendment markers",
    "structure": [
      {
        "type": "article",
        "label": "Article 325",
        "number": "325",
        "heading": "Approaches for calculating the own funds requirements for market risk",
        "local_text_span": [0, null],
        "confidence": 0.9
      }
    ],
    "references": [],
    "formulas": [],
    "tables": [],
    "footnotes": [],
    "quality": {
      "confidence": 0.9,
      "missing_or_uncertain_text": false,
      "notes": []
    }
  },
  "issues": [],
  "confidence": 0.9,
  "notes": []
}
```

If the evidence is insufficient, return `status: "needs_review"`, set `payload` to `null`, and explain the problem in `issues`.
