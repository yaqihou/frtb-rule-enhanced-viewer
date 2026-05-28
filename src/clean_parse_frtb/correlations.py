from __future__ import annotations

import re
from pathlib import Path

from clean_parse_frtb.io_utils import read_json, read_jsonl, write_jsonl
from clean_parse_frtb.models import CorrelationRecord, IssueRecord, NodeRecord, PageRecord, Provenance, ProvenanceSpan


ARTICLE_PAIR_RE = re.compile(
    r"Article\s+(\d+[a-zA-Z]?)\s+.*?(Directive\s+\d{4}/\d+/(?:EC|EU)|Regulation\s+\(?(?:EU|EC)?\)?\s+No\s+\d+/\d+)",
    re.I,
)


def build_correlations(output: Path) -> tuple[list[CorrelationRecord], list[IssueRecord]]:
    nodes = [NodeRecord.model_validate(row) for row in read_jsonl(output / "nodes.jsonl")]
    article_index = {node.number: node.id for node in nodes if node.type == "article" and node.number}
    annex_nodes = [node for node in nodes if node.type == "annex"]
    annex_id = annex_nodes[-1].id if annex_nodes else None
    rows: list[CorrelationRecord] = []
    issues: list[IssueRecord] = []

    for page_json in sorted((output / "pages").glob("page-*.json")):
        page = PageRecord.model_validate(read_json(page_json))
        if "correlation" not in page.raw_text.lower() and "directive 2006/" not in page.raw_text.lower():
            continue
        for match in ARTICLE_PAIR_RE.finditer(page.raw_text):
            current = f"Article {match.group(1)}"
            current_node_id = article_index.get(match.group(1))
            row = CorrelationRecord(
                id=f"corr-{len(rows) + 1:06d}",
                table_id="annex-iv-correlation",
                annex_id=annex_id,
                row_index=len(rows) + 1,
                current_reference=current,
                current_node_id=current_node_id,
                legacy_reference=match.group(2),
                legacy_act={"text": match.group(2)},
                source=Provenance(
                    pages=[page.page_number],
                    page_spans=[ProvenanceSpan(page_number=page.page_number)],
                    source_markdown=[str(output / "pages" / f"page-{page.page_number:04d}.md")],
                    source_page_json=[str(page_json)],
                    extraction_method="regex_correlation_candidate",
                ),
                confidence=0.35,
            )
            rows.append(row)
            if not current_node_id:
                issues.append(
                    IssueRecord(
                        id=f"issue-{row.id}-current-unresolved",
                        severity="warning",
                        type="correlation_row_unparsed",
                        source_page=page.page_number,
                        description="Correlation row current reference was not resolved to a node.",
                        evidence={"current_reference": current, "legacy_reference": match.group(2)},
                    )
                )

    write_jsonl(output / "correlation-tables.jsonl", rows)
    return rows, issues
