from __future__ import annotations

from pathlib import Path

from clean_parse_frtb.io_utils import ensure_dir, read_json, write_json
from clean_parse_frtb.models import IssueRecord, PageRecord


def export_entities(output: Path) -> list[IssueRecord]:
    assets = ensure_dir(output / "assets")
    tables_dir = ensure_dir(assets / "tables")
    formulas_dir = ensure_dir(assets / "formulas")
    issues: list[IssueRecord] = []
    for page_json in sorted((output / "pages").glob("page-*.json")):
        page = PageRecord.model_validate(read_json(page_json))
        for table in page.tables:
            table_path = tables_dir / f"{table.id}.json"
            write_json(table_path, {"id": table.id, "page_number": page.page_number, "text": table.text})
            table.asset_path = str(table_path)
            if table.confidence < 0.6:
                issues.append(
                    IssueRecord(
                        id=f"issue-{table.id}-low-confidence",
                        severity="warning",
                        type="table_extraction_low_confidence",
                        source_page=page.page_number,
                        entity_id=table.id,
                        description="Table candidate needs review before final parsing.",
                        evidence={"text_sample": table.text[:300], "confidence": table.confidence},
                    )
                )
        for formula in page.formulas:
            formula_path = formulas_dir / f"{formula.id}.json"
            write_json(
                formula_path,
                {"id": formula.id, "page_number": page.page_number, "text": formula.text},
            )
            formula.asset_path = str(formula_path)
            if formula.confidence < 0.6:
                issues.append(
                    IssueRecord(
                        id=f"issue-{formula.id}-low-confidence",
                        severity="warning",
                        type="formula_extraction_low_confidence",
                        source_page=page.page_number,
                        entity_id=formula.id,
                        description="Formula candidate needs review before final parsing.",
                        evidence={"text_sample": formula.text[:300], "confidence": formula.confidence},
                    )
                )
        write_json(page_json, page)
    return issues
