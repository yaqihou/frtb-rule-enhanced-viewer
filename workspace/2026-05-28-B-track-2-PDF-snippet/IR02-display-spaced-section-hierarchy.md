# IR02 Display-Spaced Section Hierarchy

## Scope

- Fixed missing legal `section` and `subsection` hierarchy nodes caused by PDF extraction of headings such as `S e c t i o n 2` and `S u b - S e c t i o n 3 a`.
- Added a regression for the reported Article 18 case.

## Implemented

- Added heading-candidate normalization in `src/clean_parse_frtb/hierarchy.py` for display-spaced structural heading prefixes.
- Kept normalization scoped to heading matching only, so raw extracted text and provenance remain unchanged.
- Broadened subsection matching to handle `Sub-Section - 1` and alpha suffixes such as `3a`.
- Added `test_display_spaced_section_parents_article` in `tests/test_hierarchy.py`.

## Validation

- `uv run ruff check src/clean_parse_frtb/hierarchy.py tests/test_hierarchy.py` passed.
- `uv run pytest tests/test_hierarchy.py` passed: 2 tests.
- `uv run ruff check .` passed.
- `uv run pytest` passed: 22 tests.
- Full regeneration completed: `uv run clean-parse-frtb run-all --pages all --clean`.
- Explicit validation completed: `uv run clean-parse-frtb validate --output output`.
- Viewer and review artifacts were rebuilt.

## Targeted Result

- `eu:575-2013:2026-06-26:chapter-2` now has child sections `section-1`, `section-2`, and `section-3`.
- `eu:575-2013:2026-06-26:section-2` now has child `eu:575-2013:2026-06-26:article-18`.
- `eu:575-2013:2026-06-26:article-18` now has parent `eu:575-2013:2026-06-26:section-2`.

## Deviations

- The fix does not rewrite display-spaced text in `text_original`, `text_clean`, or `text_render`; it only uses a collapsed candidate for structural heading recognition.
- The full-document validation status remains `warning` because of the pre-existing `node_label_id_consistency` warning.

## Next Gate

- Review whether heading display text should also be normalized for reviewer readability in a separate change. This was intentionally left out of this structural fix.
