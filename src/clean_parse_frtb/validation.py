from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import fitz

from clean_parse_frtb.constants import SCHEMA_VERSION
from clean_parse_frtb.io_utils import read_jsonl, write_json, write_jsonl
from clean_parse_frtb.models import IssueRecord, NodeRecord, ReferenceRecord, ValidationSummary


def validate_output(output: Path, pdf: Path | None = None) -> tuple[ValidationSummary, list[IssueRecord]]:
    issues = _load_existing_issues(output)
    checks: list[dict] = []
    metrics: dict = {}

    page_jsons = sorted((output / "pages").glob("page-*.json"))
    page_mds = sorted((output / "pages").glob("page-*.md"))
    metrics["page_json_count"] = len(page_jsons)
    metrics["page_markdown_count"] = len(page_mds)
    if pdf and pdf.exists():
        with fitz.open(pdf) as doc:
            metrics["pdf_page_count"] = doc.page_count
        _check(
            checks,
            issues,
            "page_coverage",
            len(page_jsons) == metrics["pdf_page_count"] and len(page_mds) == metrics["pdf_page_count"],
            "critical",
            "Page JSON/Markdown count must match PDF page count.",
            {"page_jsons": len(page_jsons), "page_markdown": len(page_mds), "pdf": metrics["pdf_page_count"]},
        )

    for path in [
        output / "nodes.jsonl",
        output / "references.jsonl",
        output / "correlation-tables.jsonl",
        output / "issues.jsonl",
    ]:
        ok = _jsonl_parseable(path)
        _check(checks, issues, f"jsonl_parseable:{path.name}", ok, "critical", f"{path.name} must parse as JSONL.", {})

    nodes = [NodeRecord.model_validate(row) for row in read_jsonl(output / "nodes.jsonl")]
    references = [ReferenceRecord.model_validate(row) for row in read_jsonl(output / "references.jsonl")]
    metrics["node_count"] = len(nodes)
    metrics["node_count_by_type"] = dict(Counter(node.type for node in nodes))
    metrics["reference_count"] = len(references)
    metrics["reference_count_by_status"] = dict(Counter(ref.status for ref in references))

    node_ids = [node.id for node in nodes]
    duplicate_ids = [node_id for node_id, count in Counter(node_ids).items() if count > 1]
    _check(checks, issues, "unique_node_ids", not duplicate_ids, "critical", "Node IDs must be unique.", {"duplicates": duplicate_ids[:20]})

    node_by_id = {node.id: node for node in nodes}
    broken_parents = [node.id for node in nodes if node.parent_id and node.parent_id not in node_by_id]
    broken_children = [child for node in nodes for child in node.child_ids if child not in node_by_id]
    _check(
        checks,
        issues,
        "parent_child_consistency",
        not broken_parents and not broken_children,
        "critical",
        "Parent and child IDs must exist.",
        {"broken_parents": broken_parents[:20], "broken_children": broken_children[:20]},
    )

    missing_provenance = [
        node.id for node in nodes if node.type != "document" and not node.source.pages
    ]
    _check(
        checks,
        issues,
        "provenance_coverage",
        not missing_provenance,
        "error",
        "Every non-document node must have page provenance.",
        {"missing": missing_provenance[:20]},
    )

    reference_target_errors = [
        ref.id for ref in references if ref.status == "resolved_internal" and ref.target_id not in node_by_id
    ]
    _check(
        checks,
        issues,
        "reference_target_integrity",
        not reference_target_errors,
        "critical",
        "Resolved internal references must target existing nodes.",
        {"bad_references": reference_target_errors[:20]},
    )

    issue_counts = dict(Counter(issue.severity for issue in issues))
    status = "fail" if issue_counts.get("critical", 0) else "warning" if issues else "pass"
    summary = ValidationSummary(
        schema_version=SCHEMA_VERSION,
        status=status,
        metrics=metrics,
        checks=checks,
        issue_counts=issue_counts,
    )
    write_jsonl(output / "issues.jsonl", issues)
    write_json(output / "validation-summary.json", summary)
    return summary, issues


def _load_existing_issues(output: Path) -> list[IssueRecord]:
    issues: list[IssueRecord] = []
    seen: set[str] = set()
    for row in read_jsonl(output / "issues.jsonl"):
        issue = IssueRecord.model_validate(row)
        if issue.id not in seen:
            issues.append(issue)
            seen.add(issue.id)
    return issues


def _jsonl_parseable(path: Path) -> bool:
    if not path.exists():
        return False
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            if line:
                json.loads(line)
    except Exception:
        return False
    return True


def _check(
    checks: list[dict],
    issues: list[IssueRecord],
    name: str,
    ok: bool,
    severity: str,
    description: str,
    evidence: dict,
) -> None:
    checks.append({"name": name, "status": "pass" if ok else "fail", "severity": severity})
    if ok:
        return
    issues.append(
        IssueRecord(
            id=f"issue-validation-{name.replace(':', '-')}",
            severity=severity,  # type: ignore[arg-type]
            type="validation_failure",
            description=description,
            evidence=evidence,
        )
    )
