from __future__ import annotations

import importlib.util
from pathlib import Path

import fitz

from clean_parse_frtb.io_utils import ensure_dir
from clean_parse_frtb.text_utils import page_name


def build_markitdown_pages(pdf: Path, output: Path, pages: list[int]) -> list[Path]:
    if importlib.util.find_spec("markitdown") is None:
        raise RuntimeError("MarkItDown is not installed. Install with `uv add 'markitdown[pdf]'`.")

    from markitdown import MarkItDown

    target_dir = ensure_dir(output / "markitdown-pages")
    generated: list[Path] = []
    converter = MarkItDown()
    with fitz.open(pdf) as doc:
        for page_number in pages:
            if not 1 <= page_number <= doc.page_count:
                continue
            single_page_pdf = target_dir / f"page-{page_number:04d}.pdf"
            with fitz.open() as single:
                single.insert_pdf(doc, from_page=page_number - 1, to_page=page_number - 1)
                single.save(single_page_pdf)
            result = converter.convert(str(single_page_pdf))
            markdown = getattr(result, "markdown", None) or getattr(result, "text_content", "")
            markdown_path = target_dir / page_name(page_number, "md")
            markdown_path.write_text(markdown, encoding="utf-8")
            single_page_pdf.unlink(missing_ok=True)
            generated.append(markdown_path)
    return generated
