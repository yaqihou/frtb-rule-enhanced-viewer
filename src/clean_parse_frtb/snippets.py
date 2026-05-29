from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path

from clean_parse_frtb.constants import DEFAULT_PDF
from clean_parse_frtb.io_utils import file_sha256, read_json, read_jsonl, write_json, write_jsonl
from clean_parse_frtb.models import GeometrySnippetRecord, NodeRecord, PageRecord

KIND_PADDING = {
    "node": 4.0,
    "table": 12.0,
    "formula": 8.0,
    "figure": 8.0,
    "footnote": 6.0,
    "issue_evidence": 14.0,
    "page_region": 4.0,
}


def build_geometry_snippets(output: Path, pdf: Path = DEFAULT_PDF) -> list[GeometrySnippetRecord]:
    pages = _load_pages(output)
    snippets: list[GeometrySnippetRecord] = []
    snippets_by_node: dict[str, list[str]] = defaultdict(list)
    snippets_by_entity: dict[str, str] = {}
    source_pdf = str(pdf)
    checksum = file_sha256(pdf) if pdf.exists() else None

    nodes = [NodeRecord.model_validate(row) for row in read_jsonl(output / "nodes.jsonl")]
    for node in nodes:
        if node.type == "document":
            continue
        for index, (page_number, block_ids, bbox) in enumerate(_node_regions(node, pages), start=1):
            page = pages.get(page_number)
            if not page or not bbox:
                continue
            snippet = _record(
                kind="node",
                stable_source_id=node.id,
                page=page,
                bbox=bbox,
                source_pdf=source_pdf,
                source_pdf_checksum=checksum,
                source_node_id=node.id,
                text_block_ids=block_ids,
                ordinal=index,
                confidence=node.confidence,
            )
            snippets.append(snippet)
            snippets_by_node[node.id].append(snippet.id)
        node.source.snippets = snippets_by_node.get(node.id, [])

    for page in pages.values():
        for kind, entities in [
            ("table", page.tables),
            ("formula", page.formulas),
            ("figure", page.figures),
            ("footnote", page.footnotes),
        ]:
            for index, entity in enumerate(entities, start=1):
                if not entity.bbox:
                    continue
                snippet = _record(
                    kind=kind,
                    stable_source_id=entity.id,
                    page=page,
                    bbox=entity.bbox,
                    source_pdf=source_pdf,
                    source_pdf_checksum=checksum,
                    entity_id=entity.id,
                    text_block_ids=entity.source_block_ids,
                    ordinal=index,
                    confidence=entity.confidence,
                )
                snippets.append(snippet)
                snippets_by_entity[entity.id] = snippet.id
                entity.snippet_id = snippet.id

    for page_number, page in pages.items():
        write_json(output / "pages" / f"page-{page_number:04d}.json", page)
    write_jsonl(output / "nodes.jsonl", nodes)
    write_jsonl(output / "snippets.jsonl", _dedupe_snippets(snippets))
    return _dedupe_snippets(snippets)


def _load_pages(output: Path) -> dict[int, PageRecord]:
    return {
        page.page_number: page
        for page in [
            PageRecord.model_validate(read_json(path))
            for path in sorted((output / "pages").glob("page-*.json"))
        ]
    }


def _node_regions(
    node: NodeRecord,
    pages: dict[int, PageRecord],
) -> list[tuple[int, list[str], list[float] | None]]:
    regions: dict[int, dict[str, object]] = {}
    for span in node.source.page_spans:
        page = pages.get(span.page_number)
        if not page:
            continue
        block_ids = list(span.block_ids)
        bbox = span.bbox or _union_block_bbox(page, block_ids)
        if not bbox:
            continue
        region = regions.setdefault(span.page_number, {"block_ids": [], "boxes": []})
        region["block_ids"] = [*region["block_ids"], *block_ids]  # type: ignore[index]
        region["boxes"] = [*region["boxes"], bbox]  # type: ignore[index]
    results = []
    for page_number in sorted(regions):
        region = regions[page_number]
        block_ids = list(dict.fromkeys(region["block_ids"]))  # type: ignore[arg-type]
        bbox = _union_boxes(region["boxes"])  # type: ignore[arg-type]
        results.append((page_number, block_ids, bbox))
    return results


def _union_block_bbox(page: PageRecord, block_ids: list[str]) -> list[float] | None:
    blocks = [block for block in page.text_blocks if block.id in block_ids]
    return _union_boxes([block.bbox for block in blocks])


def _union_boxes(boxes: list[list[float]]) -> list[float] | None:
    valid = [box for box in boxes if len(box) == 4]
    if not valid:
        return None
    return [
        round(min(box[0] for box in valid), 3),
        round(min(box[1] for box in valid), 3),
        round(max(box[2] for box in valid), 3),
        round(max(box[3] for box in valid), 3),
    ]


def _record(
    *,
    kind: str,
    stable_source_id: str,
    page: PageRecord,
    bbox: list[float],
    source_pdf: str,
    source_pdf_checksum: str | None,
    ordinal: int,
    source_node_id: str | None = None,
    entity_id: str | None = None,
    issue_id: str | None = None,
    text_block_ids: list[str] | None = None,
    confidence: float = 1.0,
) -> GeometrySnippetRecord:
    return GeometrySnippetRecord(
        id=_snippet_id(kind, stable_source_id, page.page_number, ordinal),
        kind=kind,  # type: ignore[arg-type]
        source_node_id=source_node_id,
        entity_id=entity_id,
        issue_id=issue_id,
        source_pdf=source_pdf,
        source_pdf_checksum=source_pdf_checksum,
        page_number=page.page_number,
        page_index=page.page_index,
        page_width=page.width,
        page_height=page.height,
        page_rotation=page.rotation,
        bbox=[round(float(value), 3) for value in bbox],
        raw_bbox=[round(float(value), 3) for value in bbox],
        raw_coordinate_origin="top_left",
        text_block_ids=text_block_ids or [],
        highlight_padding_points=KIND_PADDING.get(kind, 4.0),
        viewer_hint={"preferred_zoom": "page-width", "scroll_alignment": "center", "highlight_mode": "outline"},
        confidence=confidence,
    )


def _snippet_id(kind: str, stable_source_id: str, page_number: int, ordinal: int) -> str:
    return f"snippet:{kind}:{_slug_id(stable_source_id)}:p{page_number:04d}:{ordinal:02d}"


def _slug_id(value: str) -> str:
    return re.sub(r"[^a-zA-Z0-9]+", "-", value).strip("-").lower()


def _dedupe_snippets(snippets: list[GeometrySnippetRecord]) -> list[GeometrySnippetRecord]:
    seen: set[str] = set()
    deduped: list[GeometrySnippetRecord] = []
    for snippet in snippets:
        if snippet.id in seen:
            continue
        seen.add(snippet.id)
        deduped.append(snippet)
    return deduped
