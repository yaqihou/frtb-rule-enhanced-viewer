from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from clean_parse_frtb.io_utils import read_jsonl, write_jsonl
from clean_parse_frtb.models import IssueRecord, NodeRecord, ReferenceRecord


REFERENCE_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "point_article_paragraph",
        re.compile(
            r"\bpoint\s+\((?P<point>[0-9a-zivxlcdm]+)\)\s+of\s+"
            r"Article\s+(?P<article>\d+[a-zA-Z]?)"
            r"(?:\s*\(\s*(?P<paragraph>\d+[a-zA-Z]?)\s*\))?",
            re.I,
        ),
    ),
    (
        "article_paragraph_point",
        re.compile(
            r"\bArticle\s+(?P<article>\d+[a-zA-Z]?)"
            r"\s*\(\s*(?P<paragraph>\d+[a-zA-Z]?)\s*\)"
            r"\s*,\s*point\s+\((?P<point>[0-9a-zivxlcdm]+)\)",
            re.I,
        ),
    ),
    (
        "article_paragraph",
        re.compile(
            r"\bArticle\s+(?P<article>\d+[a-zA-Z]?)"
            r"\s*\(\s*(?P<paragraph>\d+[a-zA-Z]?)\s*\)",
            re.I,
        ),
    ),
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
        search_text = node.text_render or node.text_clean
        if not search_text:
            continue
        occupied: list[tuple[int, int]] = []
        for ref_type, pattern in REFERENCE_PATTERNS:
            for match in pattern.finditer(search_text):
                if _overlaps(match.start(), match.end(), occupied):
                    continue
                key = (node.id, match.group(0), match.start())
                if key in seen:
                    continue
                seen.add(key)
                ref_id = f"ref-{len(references) + 1:07d}"
                target_id, candidates, status, confidence, external = _resolve(
                    ref_type, match, node, index
                )
                occupied.append((match.start(), match.end()))
                if target_id == node.id:
                    continue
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
                        source_start=match.start(),
                        source_end=match.end(),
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


@dataclass(frozen=True)
class NodeIndex:
    by_key: dict[tuple[str, str], list[NodeRecord]]
    by_id: dict[str, NodeRecord]


def _node_index(nodes: list[NodeRecord]) -> NodeIndex:
    by_key: dict[tuple[str, str], list[NodeRecord]] = {}
    by_id = {node.id: node for node in nodes}
    for node in nodes:
        if node.number:
            by_key.setdefault((node.type, node.number.lower()), []).append(node)
    return NodeIndex(by_key=by_key, by_id=by_id)


def _resolve(
    ref_type: str,
    match: re.Match[str],
    source_node: NodeRecord,
    index: NodeIndex,
) -> tuple[str | None, list[dict], str, float, dict | None]:
    if ref_type in {"directive", "regulation"}:
        return None, [], "external_unresolved", 0.8, {"text": match.group(0)}
    if ref_type in {"article_paragraph", "article_paragraph_point", "point_article_paragraph"}:
        if _has_external_act_context(match.string, match.end()):
            return None, [], "external_unresolved", 0.8, {"text": match.group(0)}
        return _resolve_compound(ref_type, match, source_node, index)
    value = match.group(1).lower()
    candidate_nodes = list(index.by_key.get((ref_type, value), []))
    candidates = _score_candidates(ref_type, source_node, candidate_nodes, index)
    if len(candidates) == 1:
        return candidates[0]["id"], candidates, "resolved_internal", candidates[0]["score"], None
    if len(candidates) > 1:
        top_score = candidates[0]["score"]
        top = [candidate for candidate in candidates if candidate["score"] == top_score]
        if len(top) == 1 and top_score >= 0.75:
            return top[0]["id"], candidates, "resolved_internal", top_score, None
        return None, candidates, "ambiguous", min(top_score, 0.65), None
    return None, [], "unresolved", 0.2, None


def _resolve_compound(
    ref_type: str,
    match: re.Match[str],
    source_node: NodeRecord,
    index: NodeIndex,
) -> tuple[str | None, list[dict], str, float, dict | None]:
    groups = match.groupdict()
    article_number = groups["article"].lower()
    paragraph_number = (groups.get("paragraph") or "").lower()
    point_number = (groups.get("point") or "").lower()

    article_candidates = _score_candidates(
        "article",
        source_node,
        list(index.by_key.get(("article", article_number), [])),
        index,
    )
    if not article_candidates:
        return None, [], "unresolved", 0.2, None

    paragraph_candidates = _descendant_candidates(
        article_candidates,
        "paragraph",
        paragraph_number,
        index,
        "article_paragraph_match",
    )
    if not paragraph_candidates:
        return None, article_candidates, "unresolved", 0.35, None

    if ref_type == "article_paragraph":
        return _select_candidate(paragraph_candidates)

    point_candidates = _descendant_candidates(
        paragraph_candidates,
        "point",
        point_number,
        index,
        "article_paragraph_point_match",
    )
    if point_candidates:
        return _select_candidate(point_candidates)

    fallback = [
        {
            **candidate,
            "score": min(candidate["score"], 0.74),
            "reason": "article_paragraph_match_point_not_modeled",
            "unresolved_point": point_number,
        }
        for candidate in paragraph_candidates
    ]
    return _select_candidate(fallback)


def _descendant_candidates(
    parent_candidates: list[dict],
    child_type: str,
    child_number: str,
    index: NodeIndex,
    reason: str,
) -> list[dict]:
    candidates: list[dict] = []
    for parent_candidate in parent_candidates:
        parent = index.by_id.get(parent_candidate["id"])
        if not parent:
            continue
        for child_id in parent.child_ids:
            child = index.by_id.get(child_id)
            if child and child.type == child_type and (child.number or "").lower() == child_number:
                candidates.append(
                    {
                        "id": child.id,
                        "score": min(parent_candidate["score"] + 0.2, 0.99),
                        "reason": reason,
                    }
                )
    return sorted(candidates, key=lambda item: (-item["score"], item["id"]))


def _select_candidate(candidates: list[dict]) -> tuple[str | None, list[dict], str, float, dict | None]:
    if len(candidates) == 1:
        candidate = candidates[0]
        return candidate["id"], candidates, "resolved_internal", candidate["score"], None
    top_score = candidates[0]["score"]
    top = [candidate for candidate in candidates if candidate["score"] == top_score]
    if len(top) == 1 and top_score >= 0.75:
        return top[0]["id"], candidates, "resolved_internal", top_score, None
    return None, candidates, "ambiguous", min(top_score, 0.65), None


def _score_candidates(
    ref_type: str,
    source_node: NodeRecord,
    candidate_nodes: list[NodeRecord],
    index: NodeIndex,
) -> list[dict]:
    scored = []
    for candidate in candidate_nodes:
        score = 0.55
        reason = "global_number_match"
        if ref_type == "article" and _is_ancestor(candidate.id, source_node, index):
            score = 0.95
            reason = "current_article"
        elif ref_type == "paragraph":
            article_id = _nearest_scope_id(source_node, "article", index)
            if article_id and candidate.parent_id == article_id:
                score = 0.97
                reason = "same_article"
        elif ref_type == "point":
            paragraph_id = _nearest_scope_id(source_node, "paragraph", index)
            article_id = _nearest_scope_id(source_node, "article", index)
            if paragraph_id and candidate.parent_id == paragraph_id:
                score = 0.97
                reason = "same_paragraph"
            elif article_id and _is_descendant_of(candidate, article_id, index):
                score = 0.72
                reason = "same_article"
        elif ref_type == "annex":
            score = 0.85
            reason = "annex_number_match"
        scored.append({"id": candidate.id, "score": score, "reason": reason})
    return sorted(scored, key=lambda item: (-item["score"], item["id"]))


def _nearest_scope_id(source_node: NodeRecord, scope_type: str, index: NodeIndex) -> str | None:
    if source_node.type == scope_type:
        return source_node.id
    current_id = source_node.parent_id
    seen: set[str] = set()
    while current_id and current_id not in seen:
        seen.add(current_id)
        current = index.by_id.get(current_id)
        if not current:
            return None
        if current.type == scope_type:
            return current.id
        current_id = current.parent_id
    for ancestor_id in reversed(source_node.path):
        ancestor = index.by_id.get(ancestor_id)
        if ancestor and ancestor.type == scope_type:
            return ancestor.id
    return None


def _is_ancestor(candidate_id: str, source_node: NodeRecord, index: NodeIndex) -> bool:
    current_id = source_node.parent_id
    seen: set[str] = set()
    while current_id and current_id not in seen:
        if current_id == candidate_id:
            return True
        seen.add(current_id)
        current = index.by_id.get(current_id)
        if not current:
            return False
        current_id = current.parent_id
    return candidate_id in source_node.path


def _is_descendant_of(candidate: NodeRecord, ancestor_id: str, index: NodeIndex) -> bool:
    current_id = candidate.parent_id
    seen: set[str] = set()
    while current_id and current_id not in seen:
        if current_id == ancestor_id:
            return True
        seen.add(current_id)
        current = index.by_id.get(current_id)
        if not current:
            return False
        current_id = current.parent_id
    return False


def _overlaps(start: int, end: int, intervals: list[tuple[int, int]]) -> bool:
    return any(start < existing_end and end > existing_start for existing_start, existing_end in intervals)


def _has_external_act_context(text: str, end: int) -> bool:
    suffix = text[end : end + 80]
    return bool(re.match(r"\s+of\s+(?:Directive|Regulation)\b(?!\s+and\s+Directive)", suffix, re.I))
