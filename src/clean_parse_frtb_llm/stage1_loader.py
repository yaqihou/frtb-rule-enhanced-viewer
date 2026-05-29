from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from clean_parse_frtb.io_utils import file_sha256, read_json, read_jsonl

from clean_parse_frtb_llm.schemas import Stage1Summary


REQUIRED_STAGE1_FILES = [
    "document.json",
    "nodes.jsonl",
    "references.jsonl",
    "snippets.jsonl",
    "issues.jsonl",
    "validation-summary.json",
]


@dataclass(frozen=True)
class Stage1Artifacts:
    root: Path
    document: dict[str, Any]
    validation_summary: dict[str, Any]
    nodes: list[dict[str, Any]]
    references: list[dict[str, Any]]
    snippets: list[dict[str, Any]]
    issues: list[dict[str, Any]]
    checksums: dict[str, str]

    @property
    def nodes_by_id(self) -> dict[str, dict[str, Any]]:
        return {node["id"]: node for node in self.nodes if "id" in node}

    @property
    def snippets_by_id(self) -> dict[str, dict[str, Any]]:
        return {snippet["id"]: snippet for snippet in self.snippets if "id" in snippet}

    @property
    def snippets_by_node_id(self) -> dict[str, list[dict[str, Any]]]:
        grouped: dict[str, list[dict[str, Any]]] = {}
        for snippet in self.snippets:
            node_id = snippet.get("source_node_id")
            if node_id:
                grouped.setdefault(node_id, []).append(snippet)
        return grouped

    def article_node(self, article_number: str) -> dict[str, Any]:
        target_id = f"eu:575-2013:2026-06-26:article-{article_number.lower()}"
        node = self.nodes_by_id.get(target_id)
        if node is None:
            raise ValueError(f"Article {article_number} not found in Stage 1 nodes")
        return node

    def page_json_path(self, page_number: int) -> Path:
        return self.root / "pages" / f"page-{page_number:04d}.json"

    def page_markdown_path(self, page_number: int) -> Path:
        return self.root / "pages" / f"page-{page_number:04d}.md"

    def summary(self) -> Stage1Summary:
        document_id = self.document.get("document_id")
        checks = self.validation_summary.get("checks", [])
        metrics = self.validation_summary.get("metrics", {})
        return Stage1Summary(
            stage1_output=str(self.root),
            document_id=document_id,
            status="ready",
            validation_status=self.validation_summary.get("status"),
            counts={
                "nodes": len(self.nodes),
                "references": len(self.references),
                "snippets": len(self.snippets),
                "issues": len(self.issues),
                "pages": int(metrics.get("page_json_count", 0)),
            },
            checks=checks,
            checksums=self.checksums,
        )


def load_stage1_artifacts(root: Path) -> Stage1Artifacts:
    missing = [name for name in REQUIRED_STAGE1_FILES if not (root / name).exists()]
    if missing:
        raise FileNotFoundError(f"Missing Stage 1 artifacts under {root}: {', '.join(missing)}")
    pages_dir = root / "pages"
    if not pages_dir.exists():
        raise FileNotFoundError(f"Missing Stage 1 pages directory: {pages_dir}")

    checksums = {name: file_sha256(root / name) for name in REQUIRED_STAGE1_FILES}
    return Stage1Artifacts(
        root=root,
        document=read_json(root / "document.json"),
        validation_summary=read_json(root / "validation-summary.json"),
        nodes=read_jsonl(root / "nodes.jsonl"),
        references=read_jsonl(root / "references.jsonl"),
        snippets=read_jsonl(root / "snippets.jsonl"),
        issues=read_jsonl(root / "issues.jsonl"),
        checksums=checksums,
    )
