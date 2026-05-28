from __future__ import annotations

import re
from pathlib import Path

from clean_parse_frtb.io_utils import read_jsonl, write_jsonl
from clean_parse_frtb.models import IssueRecord, NodeRecord, ReferenceRecord


REFERENCE_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("article", re.compile(r"\bArticle\s+(\d+[a-zA-Z]?)\b")),
    ("paragraph", re.compile(r"\bparagraph\s+(\d+[a-zA-Z]?)\b", re.I)),
    ("point", re.compile(r"\bpoint\s+\(([a-z])\)", re.I)),
    ("annex", re.compile(r"\bAnnex\s+([IVXLCDM0-9]+)\b", re.I)),
    ("regulation", re.compile(r"\bRegulation\s+\(?(?:EU|EC)?\)?\s+No\s+\d+/\d+", re.I)),
    ("directive", re.compile(r"\bDirective\s+\d{4}/\d+/(?:EC|EU)\b", re.I)),
]


def build_references(output: Path) -> tuple[list[ReferenceRecord], list[IssueRecord]]:
    nodes = [NodeRecord.model_validate(row) for row in read_jsonl(output / "nodes.jsonl")]
    index = _node_index(nodes)
    references: list[ReferenceRecord] = []
    issues: list[IssueRecord] = []
    seen: set[tuple[str, str, int]] = set()

    for node in nodes:
        if not node.text_clean:
            continue
        for ref_type, pattern in REFERENCE_PATTERNS:
            for match in pattern.finditer(node.text_clean):
                key = (node.id, match.group(0), match.start())
                if key in seen:
                    continue
                seen.add(key)
                ref_id = f"ref-{len(references) + 1:07d}"
                target_id, candidates, status, confidence, external = _resolve(
                    ref_type, match, node, index
                )
                issue_ids: list[str] = []
                if status in {"ambiguous", "unresolved", "external_unresolved"}:
                    issue = IssueRecord(
                        id=f"issue-{ref_id}-{status}",
                        severity="info" if status == "external_unresolved" else "warning",
                        type="external_reference" if status == "external_unresolved" else f"{status}_reference",
                        source_page=node.source.pages[0] if node.source.pages else None,
                        node_id=node.id,
                        reference_id=ref_id,
                        description=f"Reference `{match.group(0)}` has status `{status}`.",
                        evidence={"source_text": match.group(0), "candidates": candidates},
                    )
                    issues.append(issue)
                    issue_ids.append(issue.id)
                references.append(
                    ReferenceRecord(
                        id=ref_id,
                        source_node_id=node.id,
                        source_text=match.group(0),
                        normalized_text=match.group(0).lower(),
                        reference_type=ref_type,
                        target_candidates=candidates,
                        target_id=target_id,
                        target_external=external,
                        status=status,
                        confidence=confidence,
                        source=node.source,
                        issues=issue_ids,
                    )
                )

    node_by_id = {node.id: node for node in nodes}
    for ref in references:
        node_by_id[ref.source_node_id].references.append(ref.id)
    write_jsonl(output / "references.jsonl", references)
    write_jsonl(output / "nodes.jsonl", nodes)
    return references, issues


def _node_index(nodes: list[NodeRecord]) -> dict[tuple[str, str], list[str]]:
    index: dict[tuple[str, str], list[str]] = {}
    for node in nodes:
        if node.number:
            index.setdefault((node.type, node.number.lower()), []).append(node.id)
    return index


def _resolve(
    ref_type: str,
    match: re.Match[str],
    source_node: NodeRecord,
    index: dict[tuple[str, str], list[str]],
) -> tuple[str | None, list[dict], str, float, dict | None]:
    if ref_type in {"directive", "regulation"}:
        return None, [], "external_unresolved", 0.8, {"text": match.group(0)}
    value = match.group(1).lower()
    candidates = [{"id": candidate, "score": 0.85} for candidate in index.get((ref_type, value), [])]
    candidates = [candidate for candidate in candidates if candidate["id"] != source_node.id]
    if len(candidates) == 1:
        return candidates[0]["id"], candidates, "resolved_internal", 0.85, None
    if len(candidates) > 1:
        return None, candidates, "ambiguous", 0.45, None
    return None, [], "unresolved", 0.2, None
