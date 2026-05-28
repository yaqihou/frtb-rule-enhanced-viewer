from clean_parse_frtb.text_utils import clean_legal_text, roman_to_int, slug_part


def test_roman_to_int() -> None:
    assert roman_to_int("IV") == 4
    assert roman_to_int("XII") == 12
    assert roman_to_int("bad") is None


def test_slug_part() -> None:
    assert slug_part("Article 4(1)") == "article-4-1"


def test_clean_legal_text_removes_amendment_markers() -> None:
    assert clean_legal_text("▼M8 Article 4") == "Article 4"
