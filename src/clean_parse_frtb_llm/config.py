from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


INPUT_MODES = {"pdf_snippet", "page_pdf_with_bbox", "image_crop", "text_with_bbox", "hybrid"}
ORCHESTRATORS = {"agent_harness"}


@dataclass(frozen=True)
class LlmSettings:
    input_mode: str
    orchestrator: str
    agent_task_dir: Path
    agent_result_dir: Path
    verbose: bool

    def redacted(self) -> dict[str, object]:
        return {
            "input_mode": self.input_mode,
            "orchestrator": self.orchestrator,
            "agent_task_dir": str(self.agent_task_dir),
            "agent_result_dir": str(self.agent_result_dir),
            "verbose": self.verbose,
        }


def load_settings() -> LlmSettings:
    import os

    if os.getenv("FRTB_LLM_SKIP_DOTENV") != "1":
        load_dotenv()

    settings = LlmSettings(
        input_mode=os.getenv("FRTB_LLM_INPUT_MODE", "image_crop"),
        orchestrator=os.getenv("FRTB_LLM_ORCHESTRATOR", "agent_harness"),
        agent_task_dir=Path(os.getenv("FRTB_LLM_AGENT_TASK_DIR", "agent-tasks")),
        agent_result_dir=Path(os.getenv("FRTB_LLM_AGENT_RESULT_DIR", "agent-results")),
        verbose=_bool_env("FRTB_LLM_VERBOSE", True),
    )
    validate_settings(settings)
    return settings


def validate_settings(settings: LlmSettings) -> None:
    if settings.input_mode not in INPUT_MODES:
        allowed = ", ".join(sorted(INPUT_MODES))
        raise ValueError(f"FRTB_LLM_INPUT_MODE must be one of: {allowed}")
    if settings.orchestrator not in ORCHESTRATORS:
        allowed = ", ".join(sorted(ORCHESTRATORS))
        raise ValueError(f"FRTB_LLM_ORCHESTRATOR must be one of: {allowed}")


def _bool_env(name: str, default: bool) -> bool:
    import os

    value = os.getenv(name)
    if value is None or value == "":
        return default
    return value.lower() in {"1", "true", "yes", "on"}
