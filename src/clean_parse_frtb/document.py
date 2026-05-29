from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import fitz

from clean_parse_frtb import __version__
from clean_parse_frtb.constants import DEFAULT_HTML_GLOB, DOCUMENT_ID, SCHEMA_VERSION
from clean_parse_frtb.io_utils import file_sha256, read_jsonl, write_json
from clean_parse_frtb.models import DocumentRecord, ValidationSummary


def write_document_record(output: Path, pdf: Path, validation: ValidationSummary | None = None) -> DocumentRecord:
    with fitz.open(pdf) as doc:
        page_count = doc.page_count
    supporting_sources = []
    for html in sorted(Path().glob(DEFAULT_HTML_GLOB)):
        supporting_sources.append(
            {"type": "eur_lex_html_reference", "path": str(html), "size_bytes": html.stat().st_size}
        )
    nodes = read_jsonl(output / "nodes.jsonl")
    references = read_jsonl(output / "references.jsonl")
    formula_enrichments = read_jsonl(output / "formula-enrichments.jsonl")
    snippets = read_jsonl(output / "snippets.jsonl")
    correlations = read_jsonl(output / "correlation-tables.jsonl")
    issues = read_jsonl(output / "issues.jsonl")
    generated_pages = len(list((output / "pages").glob("page-*.json")))
    record = DocumentRecord(
        schema_version=SCHEMA_VERSION,
        document_id=DOCUMENT_ID,
        source_pdf={
            "path": str(pdf),
            "size_bytes": pdf.stat().st_size,
            "sha256": file_sha256(pdf),
            "page_count": page_count,
        },
        supporting_sources=supporting_sources,
        pipeline={"name": "clean-parse-frtb", "version": __version__, "run_timestamp": datetime.now(UTC).isoformat()},
        outputs={
            "document": str(output / "document.json"),
            "nodes": str(output / "nodes.jsonl"),
            "references": str(output / "references.jsonl"),
            "formula_enrichments": str(output / "formula-enrichments.jsonl"),
            "snippets": str(output / "snippets.jsonl"),
            "correlation_tables": str(output / "correlation-tables.jsonl"),
            "issues": str(output / "issues.jsonl"),
            "validation_summary": str(output / "validation-summary.json"),
            "pages": str(output / "pages"),
        },
        counts={
            "source_pages": page_count,
            "generated_pages": generated_pages,
            "nodes": len(nodes),
            "references": len(references),
            "formula_enrichments": len(formula_enrichments),
            "snippets": len(snippets),
            "correlations": len(correlations),
            "issues": len(issues),
        },
        validation=validation.model_dump(mode="json") if validation else {},
    )
    write_json(output / "document.json", record)
    return record
