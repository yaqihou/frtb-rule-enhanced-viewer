from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

from clean_parse_frtb.constants import DOCUMENT_ID
from clean_parse_frtb.io_utils import read_json, write_jsonl
from clean_parse_frtb.models import IssueRecord, NodeRecord, PageRecord, Provenance, ProvenanceSpan
from clean_parse_frtb.text_utils import (
    clean_legal_text,
    clean_render_text,
    is_page_header_footer,
    normalize_ws,
    roman_to_int,
    slug_part,
)


HEADING_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("part", re.compile(r"^PART\s+([A-Z0-9]+)\b(?:\s+(.+))?$", re.I)),
    ("title", re.compile(r"^TITLE\s+([IVXLCDM0-9]+)\b(?:\s+(.+))?$", re.I)),
    ("chapter", re.compile(r"^CHAPTER\s+([IVXLCDM0-9]+)\b(?:\s+(.+))?$", re.I)),
    ("section", re.compile(r"^SECTION\s+([0-9A-Z]+)\b(?:\s+(.+))?$", re.I)),
    ("subsection", re.compile(r"^Sub-?Section\s+-?\s*([0-9A-Z]+[a-z]?)\b(?:\s+(.+))?$", re.I)),
    ("annex", re.compile(r"^ANNEX\s+([IVXLCDM0-9]+)\b(?:\s+(.+))?$", re.I)),
    ("article", re.compile(r"^Article\s+(\d+[a-zA-Z]?)\b(?:\s+(.+))?$", re.I)),
]

DISPLAY_SPACED_HEADING_PREFIX_RE = re.compile(
    r"^(?P<prefix>"
    r"(?:P\s*A\s*R\s*T)"
    r"|(?:T\s*I\s*T\s*L\s*E)"
    r"|(?:C\s*H\s*A\s*P\s*T\s*E\s*R)"
    r"|(?:S\s*E\s*C\s*T\s*I\s*O\s*N)"
    r"|(?:S\s*U\s*B\s*-?\s*S\s*E\s*C\s*T\s*I\s*O\s*N)"
    r"|(?:A\s*N\s*N\s*E\s*X)"
    r")\b(?P<rest>.*)$",
    re.I,
)

DISPLAY_SPACED_WORDS = {
    "ANNEX": "ANNEX",
    "CHAPTER": "CHAPTER",
    "PART": "PART",
    "SECTION": "SECTION",
    "SUB-SECTION": "Sub-Section",
    "SUBSECTION": "Subsection",
    "TITLE": "TITLE",
}

PARAGRAPH_RE = re.compile(r"^(\d+[a-z]?)\.\s+(.+)", re.I | re.S)
NUMERIC_POINT_RE = re.compile(r"^\((\d+[a-z]?)\)\s+(.+)", re.I | re.S)
POINT_RE = re.compile(r"^\(([a-z])\)\s+(.+)", re.I | re.S)
SUBPOINT_RE = re.compile(r"^\(([ivxlcdm]+)\)\s+(.+)", re.I | re.S)

CONTAINER_PARENT = {
    "part": "document",
    "title": "part",
    "chapter": "title",
    "section": "chapter",
    "subsection": "section",
    "annex": "document",
    "article": "section",
    "paragraph": "article",
    "point": "paragraph",
    "subpoint": "point",
}


def build_nodes(output: Path) -> tuple[list[NodeRecord], list[IssueRecord]]:
    pages = [PageRecord.model_validate(read_json(path)) for path in sorted((output / "pages").glob("page-*.json"))]
    builder = HierarchyBuilder(output)
    for page in pages:
        builder.ingest_page(page)
    builder.finalize()
    write_jsonl(output / "nodes.jsonl", builder.nodes)
    return builder.nodes, builder.issues


class HierarchyBuilder:
    def __init__(self, output: Path) -> None:
        self.output = output
        self.nodes: list[NodeRecord] = []
        self.issues: list[IssueRecord] = []
        self.stack: dict[str, str] = {}
        self.counts: Counter[str] = Counter()
        document = NodeRecord(
            id=DOCUMENT_ID,
            type="document",
            label="Regulation (EU) No 575/2013 consolidated 2026-06-26",
            number=None,
            heading="Regulation (EU) No 575/2013",
            path=[],
            parent_id=None,
            child_ids=[],
            order=0,
            text_original="",
            text_clean="",
            source=Provenance(pages=[], extraction_method="synthetic_document_root"),
        )
        self.nodes.append(document)
        self.by_id = {document.id: document}
        self.stack["document"] = document.id

    def ingest_page(self, page: PageRecord) -> None:
        current_article = self.stack.get("article")
        for block in page.text_blocks:
            text = clean_legal_text(block.text)
            if not text:
                continue
            if is_page_header_footer(block.text):
                continue
            heading = _match_heading(text)
            if heading:
                node_type, number, title = heading
                if node_type == "article":
                    self._clear_below("article")
                node = self._add_node(
                    node_type=node_type,
                    label=_label(node_type, number),
                    number=number,
                    heading=title,
                    text_original=block.text,
                    page=page,
                    block_id=block.id,
                )
                self.stack[node_type] = node.id
                if node_type in {"part", "title", "chapter", "section", "subsection", "annex"}:
                    self._clear_children_context(node_type)
                current_article = self.stack.get("article")
                continue

            para = PARAGRAPH_RE.match(text)
            numeric_point = NUMERIC_POINT_RE.match(text)
            point = POINT_RE.match(text)
            subpoint = SUBPOINT_RE.match(text)
            if para and current_article:
                self._clear_below("paragraph")
                node = self._add_node(
                    "paragraph",
                    para.group(1) + ".",
                    para.group(1),
                    None,
                    block.text,
                    page,
                    block.id,
                    body=para.group(2),
                )
                self.stack["paragraph"] = node.id
            elif numeric_point and self.stack.get("paragraph"):
                self._clear_below("point")
                node = self._add_node(
                    "point",
                    f"({numeric_point.group(1)})",
                    numeric_point.group(1).lower(),
                    None,
                    block.text,
                    page,
                    block.id,
                    body=numeric_point.group(2),
                )
                self.stack["point"] = node.id
            elif point and self.stack.get("paragraph"):
                self._clear_below("point")
                node = self._add_node(
                    "point",
                    f"({point.group(1)})",
                    point.group(1).lower(),
                    None,
                    block.text,
                    page,
                    block.id,
                    body=point.group(2),
                )
                self.stack["point"] = node.id
            elif subpoint and self.stack.get("point"):
                node = self._add_node(
                    "subpoint",
                    f"({subpoint.group(1)})",
                    subpoint.group(1).lower(),
                    None,
                    block.text,
                    page,
                    block.id,
                    body=subpoint.group(2),
                )
                self.stack["subpoint"] = node.id
            else:
                target_id = self._current_text_parent()
                if target_id:
                    self._append_text(target_id, block.text, page, block.id)
                elif len(text) > 40:
                    self._issue(
                        "hierarchy_transition_uncertain",
                        "warning",
                        page.page_number,
                        "Text block could not be attached to a logical node.",
                        {"text": text[:200], "block_id": block.id},
                    )

    def finalize(self) -> None:
        for node in self.nodes:
            node.text_clean = clean_legal_text(node.text_original)
            node.text_render = clean_render_text(node.text_original)
            node.confidence = 0.65 if node.issues else node.confidence
            seen_pages = sorted(set(node.source.pages))
            node.source.pages = seen_pages

    def _add_node(
        self,
        node_type: str,
        label: str,
        number: str | None,
        heading: str | None,
        text_original: str,
        page: PageRecord,
        block_id: str,
        body: str | None = None,
    ) -> NodeRecord:
        parent_id = self._find_parent(node_type)
        path = [*self.by_id[parent_id].path, parent_id] if parent_id else []
        node_id = self._make_id(node_type, number, parent_id)
        if node_id in self.by_id:
            self.counts[node_id] += 1
            node_id = f"{node_id}:n-{self.counts[node_id] + 1}"
        text = body if body is not None else text_original
        node = NodeRecord(
            id=node_id,
            type=node_type,
            label=label,
            number=number,
            heading=normalize_ws(heading or "") or None,
            path=path,
            parent_id=parent_id,
            child_ids=[],
            order=len(self.nodes),
            text_original=text,
            text_clean=clean_legal_text(text),
            source=_source(page, block_id, self.output),
            confidence=0.9,
        )
        self.nodes.append(node)
        self.by_id[node.id] = node
        if parent_id:
            self.by_id[parent_id].child_ids.append(node.id)
        return node

    def _append_text(self, node_id: str, text: str, page: PageRecord, block_id: str) -> None:
        node = self.by_id[node_id]
        block = _block_by_id(page, block_id)
        node.text_original = (node.text_original + "\n" + text).strip()
        node.source.pages.append(page.page_number)
        node.source.page_spans.append(
            ProvenanceSpan(
                page_number=page.page_number,
                block_ids=[block_id],
                bbox=block.bbox if block else None,
            )
        )
        page_json = str(self.output / "pages" / f"page-{page.page_number:04d}.json")
        page_md = str(self.output / "pages" / f"page-{page.page_number:04d}.md")
        if page_json not in node.source.source_page_json:
            node.source.source_page_json.append(page_json)
        if page_md not in node.source.source_markdown:
            node.source.source_markdown.append(page_md)

    def _find_parent(self, node_type: str) -> str | None:
        if node_type == "article":
            for candidate in ("subsection", "section", "chapter", "title", "part", "annex", "document"):
                if candidate in self.stack:
                    return self.stack[candidate]
        wanted = CONTAINER_PARENT.get(node_type)
        while wanted:
            if wanted in self.stack:
                return self.stack[wanted]
            wanted = CONTAINER_PARENT.get(wanted)
        return self.stack.get("document")

    def _current_text_parent(self) -> str | None:
        for node_type in ("subpoint", "point", "paragraph", "article", "annex", "section", "chapter"):
            if node_type in self.stack:
                return self.stack[node_type]
        return None

    def _make_id(self, node_type: str, number: str | None, parent_id: str | None) -> str:
        segment_value = number or str(self.counts[node_type] + 1)
        if node_type in {"part", "title", "chapter", "annex"}:
            roman = roman_to_int(segment_value)
            if roman is not None:
                segment_value = str(roman)
        segment = f"{node_type}-{slug_part(segment_value)}"
        if node_type in {"part", "title", "chapter", "section", "subsection", "annex", "article"}:
            return f"{DOCUMENT_ID}:{segment}"
        return f"{parent_id}:{segment}" if parent_id else f"{DOCUMENT_ID}:{segment}"

    def _clear_children_context(self, node_type: str) -> None:
        order = ["part", "title", "chapter", "section", "subsection", "annex", "article", "paragraph", "point", "subpoint"]
        if node_type not in order:
            return
        idx = order.index(node_type)
        for key in order[idx + 1 :]:
            self.stack.pop(key, None)

    def _clear_below(self, node_type: str) -> None:
        order = ["article", "paragraph", "point", "subpoint"]
        if node_type not in order:
            return
        idx = order.index(node_type)
        for key in order[idx:]:
            self.stack.pop(key, None)

    def _issue(
        self, issue_type: str, severity: str, page: int, description: str, evidence: dict
    ) -> None:
        self.issues.append(
            IssueRecord(
                id=f"issue-{issue_type}-{page:04d}-{len(self.issues) + 1:05d}",
                severity=severity,  # type: ignore[arg-type]
                type=issue_type,
                source_page=page,
                description=description,
                evidence=evidence,
            )
        )


def _match_heading(text: str) -> tuple[str, str, str | None] | None:
    first_line = text.splitlines()[0].strip()
    for candidate in _heading_candidates(first_line):
        for node_type, pattern in HEADING_PATTERNS:
            match = pattern.match(candidate)
            if match:
                return node_type, match.group(1), match.group(2)
    return None


def _heading_candidates(first_line: str) -> list[str]:
    collapsed = _collapse_display_spaced_heading(first_line)
    if collapsed == first_line:
        return [first_line]
    return [first_line, collapsed]


def _collapse_display_spaced_heading(first_line: str) -> str:
    match = DISPLAY_SPACED_HEADING_PREFIX_RE.match(first_line)
    if not match:
        return first_line
    prefix = re.sub(r"\s+", "", match.group("prefix")).upper()
    normalized_prefix = DISPLAY_SPACED_WORDS[prefix]
    rest = normalize_ws(match.group("rest"))
    rest = re.sub(r"^([0-9IVXLCDM]+)\s+([a-z])\b", r"\1\2", rest, flags=re.I)
    return normalize_ws(f"{normalized_prefix} {rest}")


def _label(node_type: str, number: str) -> str:
    if node_type == "article":
        return f"Article {number}"
    if node_type == "annex":
        return f"ANNEX {number}"
    return f"{node_type.upper()} {number}"


def _source(page: PageRecord, block_id: str, output: Path) -> Provenance:
    block = _block_by_id(page, block_id)
    return Provenance(
        pages=[page.page_number],
        page_spans=[
            ProvenanceSpan(
                page_number=page.page_number,
                block_ids=[block_id],
                bbox=block.bbox if block else None,
            )
        ],
        source_markdown=[str(output / "pages" / f"page-{page.page_number:04d}.md")],
        source_page_json=[str(output / "pages" / f"page-{page.page_number:04d}.json")],
        extraction_method="pymupdf_text_rules",
    )


def _block_by_id(page: PageRecord, block_id: str):
    return next((block for block in page.text_blocks if block.id == block_id), None)
