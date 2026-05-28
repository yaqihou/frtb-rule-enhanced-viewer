from __future__ import annotations

from pathlib import Path

from clean_parse_frtb.io_utils import ensure_dir, read_json, write_json
from clean_parse_frtb.models import IssueRecord, PageRecord
from clean_parse_frtb.text_utils import page_name


def build_markdown_for_output(output: Path) -> list[IssueRecord]:
    pages_dir = ensure_dir(output / "pages")
    issues: list[IssueRecord] = []
    for page_json in sorted(pages_dir.glob("page-*.json")):
        page = PageRecord.model_validate(read_json(page_json))
        page_issues = write_page_markdown(page, page_json)
        issues.extend(page_issues)
        page.issues.extend(issue.id for issue in page_issues)
        write_json(page_json, page)
    return issues


def write_page_markdown(page: PageRecord, page_json: Path) -> list[IssueRecord]:
    path = page_json.with_suffix(".md")
    lines = [
        "---",
        f"page_number: {page.page_number}",
        f"page_label: {page.page_label or ''}",
        f"source_page_json: {page_json.as_posix()}",
        "---",
        "",
        f"# Page {page.page_number}",
        "",
    ]
    entity_by_block = _entity_markers(page)
    for block in page.text_blocks:
        if _is_heading(block.text):
            lines.append(f"## {block.text}")
        else:
            lines.append(block.text)
        for marker in entity_by_block.get(block.id, []):
            lines.append(marker)
        lines.append("")
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")

    issues: list[IssueRecord] = []
    md_text_len = len("\n".join(line for line in lines if not line.startswith("---")))
    if page.raw_text and md_text_len < len(page.raw_text) * 0.55:
        issues.append(
            IssueRecord(
                id=f"issue-page-{page.page_number:04d}-markdown-reconstruction",
                severity="warning",
                type="markdown_reconstruction_mismatch",
                source_page=page.page_number,
                description="Markdown reconstruction is much shorter than raw page text.",
                evidence={"raw_text_length": len(page.raw_text), "markdown_length": md_text_len},
            )
        )
    return issues


def _entity_markers(page: PageRecord) -> dict[str, list[str]]:
    markers: dict[str, list[str]] = {}
    for entity in [*page.tables, *page.formulas, *page.figures, *page.footnotes]:
        marker = f"<!-- entity:{entity.id} type:{entity.type} confidence:{entity.confidence:.2f} -->"
        for block_id in entity.source_block_ids:
            markers.setdefault(block_id, []).append(marker)
    return markers


def _is_heading(text: str) -> bool:
    stripped = text.strip()
    if len(stripped) > 120:
        return False
    return stripped.isupper() or stripped.startswith(("Article ", "ANNEX ", "CHAPTER ", "TITLE "))


def markdown_path_for_page(output: Path, page_number: int) -> Path:
    return output / "pages" / page_name(page_number, "md")
