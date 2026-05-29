from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

import fitz

from clean_parse_frtb.constants import SCHEMA_VERSION
from clean_parse_frtb.enrichments import validate_formula_enrichments
from clean_parse_frtb.io_utils import read_jsonl, write_json, write_jsonl
from clean_parse_frtb.models import (
    GeometrySnippetRecord,
    IssueRecord,
    NodeRecord,
    ReferenceRecord,
    ValidationSummary,
)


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
        output / "snippets.jsonl",
        output / "correlation-tables.jsonl",
        output / "issues.jsonl",
    ]:
        ok = _jsonl_parseable(path)
        _check(checks, issues, f"jsonl_parseable:{path.name}", ok, "critical", f"{path.name} must parse as JSONL.", {})
    if (output / "formula-enrichments.jsonl").exists():
        ok = _jsonl_parseable(output / "formula-enrichments.jsonl")
        _check(
            checks,
            issues,
            "jsonl_parseable:formula-enrichments.jsonl",
            ok,
            "critical",
            "formula-enrichments.jsonl must parse as JSONL.",
            {},
        )

    nodes = [NodeRecord.model_validate(row) for row in read_jsonl(output / "nodes.jsonl")]
    references = [ReferenceRecord.model_validate(row) for row in read_jsonl(output / "references.jsonl")]
    snippets = [GeometrySnippetRecord.model_validate(row) for row in read_jsonl(output / "snippets.jsonl")]
    metrics["node_count"] = len(nodes)
    metrics["node_count_by_type"] = dict(Counter(node.type for node in nodes))
    metrics["reference_count"] = len(references)
    metrics["reference_count_by_status"] = dict(Counter(ref.status for ref in references))
    metrics["snippet_count"] = len(snippets)
    metrics["snippet_count_by_kind"] = dict(Counter(snippet.kind for snippet in snippets))
    metrics["formula_enrichment_count"] = len(read_jsonl(output / "formula-enrichments.jsonl"))

    node_ids = [node.id for node in nodes]
    duplicate_ids = [node_id for node_id, count in Counter(node_ids).items() if count > 1]
    _check(checks, issues, "unique_node_ids", not duplicate_ids, "critical", "Node IDs must be unique.", {"duplicates": duplicate_ids[:20]})

    node_by_id = {node.id: node for node in nodes}
    broken_parents = [node.id for node in nodes if node.parent_id and node.parent_id not in node_by_id]
    broken_children = [child for node in nodes for child in node.child_ids if child not in node_by_id]
    missing_child_backlinks = [
        {"parent_id": node.id, "child_id": child}
        for node in nodes
        for child in node.child_ids
        if child in node_by_id and node_by_id[child].parent_id != node.id
    ]
    missing_parent_child_links = [
        {"parent_id": node.parent_id, "child_id": node.id}
        for node in nodes
        if node.parent_id and node.parent_id in node_by_id and node.id not in node_by_id[node.parent_id].child_ids
    ]
    _check(
        checks,
        issues,
        "parent_child_consistency",
        not broken_parents
        and not broken_children
        and not missing_child_backlinks
        and not missing_parent_child_links,
        "critical",
        "Parent and child IDs must exist and agree bidirectionally.",
        {
            "broken_parents": broken_parents[:20],
            "broken_children": broken_children[:20],
            "missing_child_backlinks": missing_child_backlinks[:20],
            "missing_parent_child_links": missing_parent_child_links[:20],
        },
    )

    path_errors = _path_errors(nodes, node_by_id)
    _check(
        checks,
        issues,
        "node_path_consistency",
        not path_errors,
        "error",
        "Stored node paths must match parent chains.",
        {"path_errors": path_errors[:20]},
    )

    label_errors = _label_errors(nodes)
    _check(
        checks,
        issues,
        "node_label_id_consistency",
        not label_errors,
        "warning",
        "Node labels and ID suffixes must match node type and number.",
        {"label_errors": label_errors[:20]},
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

    snippet_errors = _snippet_errors(snippets, nodes, pdf)
    _check(
        checks,
        issues,
        "geometry_snippet_integrity",
        not snippet_errors,
        "error",
        "Geometry snippets must have valid pages, bboxes, and node/entity references.",
        {"snippet_errors": snippet_errors[:30]},
    )

    enrichment_issues = validate_formula_enrichments(output)
    issues.extend(issue for issue in enrichment_issues if issue.id not in {existing.id for existing in issues})
    _check(
        checks,
        issues,
        "formula_enrichment_integrity",
        not enrichment_issues,
        "error",
        "Formula enrichments must target existing nodes/pages and include notation.",
        {"bad_enrichments": [issue.id for issue in enrichment_issues[:20]]},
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


def _path_errors(nodes: list[NodeRecord], node_by_id: dict[str, NodeRecord]) -> list[dict]:
    errors = []
    for node in nodes:
        expected: list[str] = []
        current_id = node.parent_id
        seen: set[str] = set()
        while current_id:
            if current_id in seen:
                errors.append({"id": node.id, "error": "parent_cycle", "cycle_at": current_id})
                break
            seen.add(current_id)
            parent = node_by_id.get(current_id)
            if not parent:
                break
            expected.append(parent.id)
            current_id = parent.parent_id
        expected = list(reversed(expected))
        if node.path != expected:
            errors.append({"id": node.id, "expected": expected, "actual": node.path})
    return errors


def _label_errors(nodes: list[NodeRecord]) -> list[dict]:
    errors = []
    for node in nodes:
        expected_label = _expected_label(node)
        if expected_label and node.label != expected_label:
            errors.append({"id": node.id, "field": "label", "expected": expected_label, "actual": node.label})
        expected_suffix = _expected_id_suffix(node)
        if expected_suffix and not node.id.endswith(expected_suffix):
            errors.append({"id": node.id, "field": "id", "expected_suffix": expected_suffix})
    return errors


def _snippet_errors(
    snippets: list[GeometrySnippetRecord],
    nodes: list[NodeRecord],
    pdf: Path | None,
) -> list[dict]:
    errors: list[dict] = []
    node_ids = {node.id for node in nodes}
    snippet_ids = {snippet.id for snippet in snippets}
    page_count = None
    if pdf and pdf.exists():
        with fitz.open(pdf) as doc:
            page_count = doc.page_count
    for node in nodes:
        for snippet_id in node.source.snippets:
            if snippet_id not in snippet_ids:
                errors.append({"id": snippet_id, "node_id": node.id, "error": "missing_snippet_record"})
    for snippet in snippets:
        if snippet.source_node_id and snippet.source_node_id not in node_ids:
            errors.append({"id": snippet.id, "node_id": snippet.source_node_id, "error": "unknown_node"})
        if page_count and not (1 <= snippet.page_number <= page_count):
            errors.append({"id": snippet.id, "page_number": snippet.page_number, "error": "page_out_of_range"})
        bbox_error = _bbox_error(snippet.bbox, snippet.page_width, snippet.page_height)
        if bbox_error:
            errors.append({"id": snippet.id, "bbox": snippet.bbox, "error": bbox_error})
        if snippet.bbox_units != "pdf_points" or snippet.coordinate_origin not in {"top_left", "bottom_left"}:
            errors.append({"id": snippet.id, "error": "invalid_coordinate_metadata"})
    return errors


def _bbox_error(bbox: list[float], page_width: float, page_height: float) -> str | None:
    if len(bbox) != 4:
        return "bbox_shape"
    x0, y0, x1, y1 = bbox
    if x0 >= x1 or y0 >= y1:
        return "bbox_order"
    if x0 < 0 or y0 < 0 or x1 > page_width or y1 > page_height:
        return "bbox_out_of_bounds"
    return None


def _expected_label(node: NodeRecord) -> str | None:
    if not node.number:
        return None
    if node.type == "article":
        return f"Article {node.number}"
    if node.type == "annex":
        return f"ANNEX {node.number}"
    if node.type in {"part", "title", "chapter", "section", "subsection"}:
        return f"{node.type.upper()} {node.number}"
    if node.type == "paragraph":
        return f"{node.number}."
    if node.type in {"point", "subpoint"}:
        return f"({node.number})"
    return None


def _expected_id_suffix(node: NodeRecord) -> str | None:
    if node.type == "document" or not node.number:
        return None
    slug = re.sub(r"[^a-z0-9]+", "-", node.number.lower()).strip("-") or node.number.lower()
    return f":{node.type}-{slug}"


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
