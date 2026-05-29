from __future__ import annotations

from pathlib import Path

from clean_parse_frtb.io_utils import read_json, read_jsonl, write_jsonl
from clean_parse_frtb.models import FormulaEnrichmentRecord, IssueRecord


def merge_formula_enrichments(output: Path, enrichments_path: Path) -> list[FormulaEnrichmentRecord]:
    existing = [
        FormulaEnrichmentRecord.model_validate(row)
        for row in read_jsonl(output / "formula-enrichments.jsonl")
    ]
    incoming = [FormulaEnrichmentRecord.model_validate(row) for row in read_jsonl(enrichments_path)]
    by_id = {record.id: record for record in existing}
    for record in incoming:
        by_id[record.id] = record
    merged = sorted(by_id.values(), key=lambda record: (record.source_page, record.node_id, record.id))
    write_jsonl(output / "formula-enrichments.jsonl", merged)
    return merged


def validate_formula_enrichments(output: Path) -> list[IssueRecord]:
    nodes = {row["id"] for row in read_jsonl(output / "nodes.jsonl")}
    pages = {row["page_number"] for row in _page_rows(output)}
    issues: list[IssueRecord] = []
    for row in read_jsonl(output / "formula-enrichments.jsonl"):
        record = FormulaEnrichmentRecord.model_validate(row)
        if record.node_id not in nodes:
            issues.append(
                IssueRecord(
                    id=f"issue-{record.id}-missing-node",
                    severity="error",
                    type="formula_enrichment_target_missing",
                    source_page=record.source_page,
                    node_id=record.node_id,
                    description="Formula enrichment targets a missing node.",
                    evidence={"enrichment_id": record.id, "node_id": record.node_id},
                )
            )
        if record.source_page not in pages:
            issues.append(
                IssueRecord(
                    id=f"issue-{record.id}-missing-page",
                    severity="error",
                    type="formula_enrichment_page_missing",
                    source_page=record.source_page,
                    node_id=record.node_id,
                    description="Formula enrichment references a missing page artifact.",
                    evidence={"enrichment_id": record.id, "source_page": record.source_page},
                )
            )
        if not record.latex.strip() or not record.markdown.strip():
            issues.append(
                IssueRecord(
                    id=f"issue-{record.id}-empty-notation",
                    severity="warning",
                    type="formula_enrichment_empty_notation",
                    source_page=record.source_page,
                    node_id=record.node_id,
                    description="Formula enrichment must include non-empty LaTeX and Markdown notation.",
                    evidence={"enrichment_id": record.id},
                )
            )
    return issues


def _page_rows(output: Path) -> list[dict]:
    rows = []
    for path in sorted((output / "pages").glob("page-*.json")):
        try:
            rows.append(read_json(path))
        except Exception:
            continue
    return rows
