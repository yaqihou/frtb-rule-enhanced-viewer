from pathlib import Path

from clean_parse_frtb.hierarchy import build_nodes
from clean_parse_frtb.io_utils import write_json
from clean_parse_frtb.models import PageRecord


def test_numeric_definition_points_are_modeled_as_points(tmp_path: Path) -> None:
    pages = tmp_path / "pages"
    page = PageRecord(
        page_index=0,
        page_number=1,
        width=595,
        height=842,
        rotation=0,
        text_blocks=[
            {
                "id": "p0001-b0001",
                "text": "Article 4\nDefinitions",
                "bbox": [0, 0, 100, 20],
                "block_no": 1,
                "line_count": 2,
            },
            {
                "id": "p0001-b0002",
                "text": "1. For the purposes of this Regulation, the following definitions apply:",
                "bbox": [0, 20, 100, 40],
                "block_no": 2,
                "line_count": 1,
            },
            {
                "id": "p0001-b0003",
                "text": "(1) ‘credit institution’ means an undertaking whose business is any of the following:",
                "bbox": [0, 40, 100, 60],
                "block_no": 3,
                "line_count": 1,
            },
        ],
        raw_text="",
        markdown_path="output/pages/page-0001.md",
    )
    write_json(pages / "page-0001.json", page)

    nodes, issues = build_nodes(tmp_path)

    point = next(node for node in nodes if node.id.endswith(":article-4:paragraph-1:point-1"))
    assert point.type == "point"
    assert point.number == "1"
    assert point.label == "(1)"
    assert "credit institution" in point.text_clean
    assert issues == []


def test_display_spaced_section_parents_article(tmp_path: Path) -> None:
    pages = tmp_path / "pages"
    page = PageRecord(
        page_index=0,
        page_number=46,
        width=595,
        height=842,
        rotation=0,
        text_blocks=[
            {
                "id": "p0046-b0001",
                "text": "CHAPTER 2",
                "bbox": [0, 0, 100, 20],
                "block_no": 1,
                "line_count": 1,
            },
            {
                "id": "p0046-b0002",
                "text": "Prudential consolidation",
                "bbox": [0, 20, 100, 40],
                "block_no": 2,
                "line_count": 1,
            },
            {
                "id": "p0046-b0003",
                "text": "S e c t i o n 2",
                "bbox": [0, 40, 100, 60],
                "block_no": 3,
                "line_count": 1,
            },
            {
                "id": "p0046-b0004",
                "text": "M e t h o d s f o r p r u d e n t i a l c o n s o l i d a t i o n",
                "bbox": [0, 60, 100, 80],
                "block_no": 4,
                "line_count": 1,
            },
            {
                "id": "p0046-b0005",
                "text": "Article 18\nMethods of prudential consolidation",
                "bbox": [0, 80, 100, 120],
                "block_no": 5,
                "line_count": 2,
            },
        ],
        raw_text="",
        markdown_path="output/pages/page-0046.md",
    )
    write_json(pages / "page-0046.json", page)

    nodes, issues = build_nodes(tmp_path)

    section = next(node for node in nodes if node.id.endswith(":section-2"))
    article = next(node for node in nodes if node.id.endswith(":article-18"))
    assert section.type == "section"
    assert section.parent_id is not None and section.parent_id.endswith(":chapter-2")
    assert article.parent_id == section.id
    assert article.id in section.child_ids
    assert issues == []
