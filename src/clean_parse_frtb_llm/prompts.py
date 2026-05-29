from __future__ import annotations

import json

from clean_parse_frtb_llm.schemas import RegionParsePayload

PROMPT_TEMPLATE_ID = "bounded-region-parser-v1"
REGION_SCHEMA_ID = "llm-region-parse-v1"


def build_region_prompt(stage1_context: dict) -> str:
    schema = json.dumps(RegionParsePayload.model_json_schema(), indent=2, sort_keys=True)
    return (
        "Parse the supplied bounded EU regulation region into strict JSON.\n"
        "Use only text visible in the Stage 1 source context.\n"
        "Preserve legal labels and article numbers exactly.\n\n"
        f"STAGE 1 CONTEXT:\n{json.dumps(stage1_context, ensure_ascii=False, indent=2)}\n\n"
        f"OUTPUT JSON SCHEMA:\n{schema}\n"
    )
