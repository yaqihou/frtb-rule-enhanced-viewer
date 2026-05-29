from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from clean_parse_frtb.io_utils import stable_json, write_json, write_jsonl

from clean_parse_frtb_llm.config import LlmSettings
from clean_parse_frtb_llm.prompts import PROMPT_TEMPLATE_ID, REGION_SCHEMA_ID, build_region_prompt
from clean_parse_frtb_llm.schemas import LlmInputRecord, LlmRunRecord, ParserTaskRecord, RegionParsePayload
from clean_parse_frtb_llm.stage1_loader import Stage1Artifacts, load_stage1_artifacts


def build_inputs(
    stage1_output: Path,
    llm_output: Path,
    pages: str,
    settings: LlmSettings,
) -> list[LlmInputRecord]:
    artifacts = load_stage1_artifacts(stage1_output)
    inputs = build_input_records(artifacts, pages, settings)
    llm_output.mkdir(parents=True, exist_ok=True)
    write_json(llm_output / "llm-run.json", _run_record(artifacts, llm_output, inputs, settings))
    write_jsonl(llm_output / "llm-inputs.jsonl", inputs)
    write_parser_tasks(llm_output, inputs, settings)
    return inputs


def write_parser_tasks(
    llm_output: Path, inputs: list[LlmInputRecord], settings: LlmSettings
) -> list[ParserTaskRecord]:
    task_dir = llm_output / settings.agent_task_dir
    task_dir.mkdir(parents=True, exist_ok=True)
    tasks = [
        ParserTaskRecord(
            task_id=f"parser-task-{index:05d}",
            parser_agent="stage2-region-parser",
            instructions_file="agents/stage2-region-parser.md",
            input=record,
            expected_response_schema=RegionParsePayload.model_json_schema(),
        )
        for index, record in enumerate(inputs, start=1)
    ]
    for task in tasks:
        write_json(task_dir / f"{task.task_id}.json", task)
    write_jsonl(task_dir / "tasks.jsonl", tasks)
    return tasks


def build_input_records(
    artifacts: Stage1Artifacts,
    pages: str,
    settings: LlmSettings,
) -> list[LlmInputRecord]:
    article_numbers = _article_numbers_from_selection(pages, artifacts)
    return [_build_article_input(artifacts, article_number, settings) for article_number in article_numbers]


def _build_article_input(
    artifacts: Stage1Artifacts,
    article_number: str,
    settings: LlmSettings,
) -> LlmInputRecord:
    node = artifacts.article_node(article_number)
    snippets = _node_snippets(artifacts, node)
    page_numbers = sorted({int(snippet["page_number"]) for snippet in snippets})
    bboxes = [snippet["bbox"] for snippet in snippets]
    context = _stage1_context(node, artifacts, page_numbers)
    prompt = build_region_prompt(context)
    input_sha = _sha256({"context": context, "prompt": prompt, "input_mode": settings.input_mode})
    article_slug = article_number.lower().replace(" ", "-")
    return LlmInputRecord(
        id=f"llm-input:article-{article_slug}:v1",
        document_id=artifacts.document.get("document_id", "eu:575-2013:2026-06-26"),
        stage1_run_id=str(artifacts.document.get("pipeline", {}).get("run_id", "stage1-current")),
        source_node_id=node["id"],
        source_snippet_ids=[snippet["id"] for snippet in snippets],
        page_numbers=page_numbers,
        bboxes=bboxes,
        input_mode=settings.input_mode,
        stage1_context=context,
        prompt_template_id=PROMPT_TEMPLATE_ID,
        schema_id=REGION_SCHEMA_ID,
        input_sha256=input_sha,
    )


def _node_snippets(artifacts: Stage1Artifacts, node: dict[str, Any]) -> list[dict[str, Any]]:
    snippet_ids = node.get("source", {}).get("snippets", [])
    by_id = artifacts.snippets_by_id
    snippets = [by_id[snippet_id] for snippet_id in snippet_ids if snippet_id in by_id]
    if snippets:
        return snippets
    return artifacts.snippets_by_node_id.get(node["id"], [])


def _stage1_context(
    node: dict[str, Any], artifacts: Stage1Artifacts, page_numbers: list[int]
) -> dict[str, Any]:
    child_nodes = [artifacts.nodes_by_id[child_id] for child_id in node.get("child_ids", []) if child_id in artifacts.nodes_by_id]
    return {
        "node_id_hint": node["id"],
        "node_type_hint": node.get("type"),
        "label": node.get("label"),
        "number": node.get("number"),
        "heading_hint": node.get("heading"),
        "text_original": node.get("text_original", ""),
        "text_clean": node.get("text_clean", ""),
        "page_numbers": page_numbers,
        "child_count": len(child_nodes),
        "children": [
            {
                "id": child.get("id"),
                "type": child.get("type"),
                "label": child.get("label"),
                "number": child.get("number"),
                "text_clean": child.get("text_clean", ""),
            }
            for child in child_nodes
        ],
    }


def _article_numbers_from_selection(pages: str, artifacts: Stage1Artifacts) -> list[str]:
    selection = pages.strip()
    if selection == "prototype":
        return ["115", "325"]
    if selection == "all":
        return [str(node["number"]) for node in artifacts.nodes if node.get("type") == "article" and node.get("number")]
    if selection.startswith("articles:"):
        selection = selection.removeprefix("articles:")
    if selection.startswith("article:"):
        selection = selection.removeprefix("article:")
    numbers = []
    for raw in selection.split(","):
        value = raw.strip().lower().removeprefix("article-").removeprefix("article ")
        if value:
            numbers.append(value)
    return numbers


def _run_record(
    artifacts: Stage1Artifacts,
    llm_output: Path,
    inputs: list[LlmInputRecord],
    settings: LlmSettings,
) -> LlmRunRecord:
    created = datetime.now(UTC).isoformat()
    return LlmRunRecord(
        run_id=f"llm-run:{created}",
        created_at=created,
        stage1_output_path=str(artifacts.root),
        stage1_input_checksums=artifacts.checksums,
        orchestrator=settings.orchestrator,
        input_mode=settings.input_mode,
        prompt_template_ids=[PROMPT_TEMPLATE_ID],
        schema_ids=[REGION_SCHEMA_ID],
        agent_task_dir=str(llm_output / settings.agent_task_dir),
        agent_result_dir=str(llm_output / settings.agent_result_dir),
        counts={"inputs": len(inputs)},
        status="inputs_built",
    )


def _sha256(data: object) -> str:
    return hashlib.sha256(stable_json(data).encode("utf-8")).hexdigest()
