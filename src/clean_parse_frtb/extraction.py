from __future__ import annotations

import re
from pathlib import Path

import fitz

from clean_parse_frtb.io_utils import ensure_dir, write_json
from clean_parse_frtb.models import EntityCandidate, PageRecord, TextBlock
from clean_parse_frtb.text_utils import normalize_ws, page_name


FORMULA_HINT = re.compile(r"[=∑√≤≥×÷]|\b(?:where|formula|ratio|RW|K|EAD|CVA|SA-|IMA)\b")
FOOTNOTE_HINT = re.compile(r"^\(?\d+\)?\s")


def parse_page_selection(selection: str | None, page_count: int) -> list[int]:
    if not selection or selection == "all":
        return list(range(1, page_count + 1))
    if selection == "prototype":
        raise ValueError("prototype page selection requires a prototype manifest")
    pages: set[int] = set()
    for part in selection.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            start_s, end_s = part.split("-", 1)
            start = int(start_s)
            end = int(end_s)
            pages.update(range(start, end + 1))
        else:
            pages.add(int(part))
    return [page for page in sorted(pages) if 1 <= page <= page_count]


def inspect_pdf(pdf: Path) -> dict:
    with fitz.open(pdf) as doc:
        return {
            "path": str(pdf),
            "page_count": doc.page_count,
            "metadata": dict(doc.metadata or {}),
            "needs_pass": doc.needs_pass,
            "is_pdf": doc.is_pdf,
        }


def extract_pages(pdf: Path, output: Path, pages: list[int] | None = None) -> list[PageRecord]:
    pages_dir = ensure_dir(output / "pages")
    records: list[PageRecord] = []
    with fitz.open(pdf) as doc:
        selected = pages or list(range(1, doc.page_count + 1))
        labels = _page_labels(doc)
        for page_number in selected:
            page = doc.load_page(page_number - 1)
            record = _extract_page(page, page_number, labels.get(page_number), pages_dir)
            write_json(pages_dir / page_name(page_number, "json"), record)
            records.append(record)
    return records


def _page_labels(doc: fitz.Document) -> dict[int, str]:
    labels: dict[int, str] = {}
    try:
        for index in range(doc.page_count):
            label = doc.get_page_labels()[index] if index < len(doc.get_page_labels()) else None
            if label:
                labels[index + 1] = str(label)
    except Exception:
        return labels
    return labels


def _extract_page(page: fitz.Page, page_number: int, label: str | None, pages_dir: Path) -> PageRecord:
    data = page.get_text("dict", sort=True)
    text_blocks: list[TextBlock] = []
    raw_parts: list[str] = []
    tables: list[EntityCandidate] = []
    formulas: list[EntityCandidate] = []
    footnotes: list[EntityCandidate] = []

    for block in data.get("blocks", []):
        if block.get("type") != 0:
            continue
        block_no = int(block.get("number", len(text_blocks)))
        lines = block.get("lines", [])
        text = "\n".join(
            normalize_ws("".join(span.get("text", "") for span in line.get("spans", [])))
            for line in lines
        )
        text = text.strip()
        if not text:
            continue
        block_id = f"p{page_number:04d}-b{block_no:04d}"
        bbox = [round(float(v), 3) for v in block.get("bbox", [0, 0, 0, 0])]
        text_blocks.append(
            TextBlock(id=block_id, text=text, bbox=bbox, block_no=block_no, line_count=len(lines))
        )
        raw_parts.append(text)

        lower = text.lower()
        if _looks_like_table(text):
            tables.append(
                EntityCandidate(
                    id=f"p{page_number:04d}-table-{len(tables) + 1:03d}",
                    type="table",
                    text=text,
                    bbox=bbox,
                    confidence=0.45,
                    source_block_ids=[block_id],
                    data={"reason": "aligned numeric/legal-reference block"},
                )
            )
        if FORMULA_HINT.search(text) and len(text) < 700:
            formulas.append(
                EntityCandidate(
                    id=f"p{page_number:04d}-formula-{len(formulas) + 1:03d}",
                    type="formula",
                    text=text,
                    bbox=bbox,
                    confidence=0.35 if "=" in text else 0.25,
                    source_block_ids=[block_id],
                )
            )
        if FOOTNOTE_HINT.match(text) and (bbox[1] > page.rect.height * 0.72 or "oj l" in lower):
            footnotes.append(
                EntityCandidate(
                    id=f"p{page_number:04d}-footnote-{len(footnotes) + 1:03d}",
                    type="footnote",
                    text=text,
                    bbox=bbox,
                    confidence=0.55,
                    source_block_ids=[block_id],
                )
            )

    raw_text = "\n".join(raw_parts)
    return PageRecord(
        page_index=page_number - 1,
        page_number=page_number,
        page_label=label,
        width=round(float(page.rect.width), 3),
        height=round(float(page.rect.height), 3),
        rotation=page.rotation,
        text_blocks=text_blocks,
        tables=tables,
        formulas=formulas,
        figures=[],
        footnotes=footnotes,
        raw_text=raw_text,
        markdown_path=str(pages_dir / page_name(page_number, "md")),
        issues=[],
        metrics={
            "text_block_count": len(text_blocks),
            "raw_text_length": len(raw_text),
            "table_candidate_count": len(tables),
            "formula_candidate_count": len(formulas),
            "footnote_candidate_count": len(footnotes),
        },
    )


def _looks_like_table(text: str) -> bool:
    lines = [line for line in text.splitlines() if line.strip()]
    if len(lines) < 3:
        return False
    numeric_lines = sum(1 for line in lines if len(re.findall(r"\d", line)) >= 3)
    multi_gap_lines = sum(1 for line in lines if re.search(r"\S\s{2,}\S", line))
    return numeric_lines >= 2 or multi_gap_lines >= 2
