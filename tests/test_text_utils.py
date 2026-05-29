from clean_parse_frtb.text_utils import clean_legal_text, clean_render_text, is_page_header_footer, roman_to_int, slug_part


def test_roman_to_int() -> None:
    assert roman_to_int("IV") == 4
    assert roman_to_int("XII") == 12
    assert roman_to_int("bad") is None


def test_slug_part() -> None:
    assert slug_part("Article 4(1)") == "article-4-1"


def test_clean_legal_text_removes_amendment_markers() -> None:
    assert clean_legal_text("▼M8 Article 4") == "Article 4"


def test_clean_render_text_preserves_line_breaks() -> None:
    assert clean_render_text("First line\n▼M8\nSecond line") == "First line\nSecond line"


def test_is_page_header_footer() -> None:
    assert is_page_header_footer("02013R0575 — EN — 26.06.2026 — 021.001 — 338")
    assert not is_page_header_footer("Article 338")
