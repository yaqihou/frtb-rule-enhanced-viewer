from __future__ import annotations

import pytest

from clean_parse_frtb_llm.config import load_settings


def test_load_settings_defaults_to_agent_harness(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FRTB_LLM_SKIP_DOTENV", "1")
    for name in [
        "FRTB_LLM_INPUT_MODE",
        "FRTB_LLM_ORCHESTRATOR",
        "FRTB_LLM_AGENT_TASK_DIR",
        "FRTB_LLM_AGENT_RESULT_DIR",
    ]:
        monkeypatch.delenv(name, raising=False)

    settings = load_settings()

    assert settings.input_mode == "image_crop"
    assert settings.orchestrator == "agent_harness"
    assert str(settings.agent_task_dir) == "agent-tasks"
    assert str(settings.agent_result_dir) == "agent-results"


def test_load_settings_reports_agent_paths(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FRTB_LLM_SKIP_DOTENV", "1")
    monkeypatch.setenv("FRTB_LLM_AGENT_TASK_DIR", "custom-tasks")

    settings = load_settings()

    assert settings.redacted()["agent_task_dir"] == "custom-tasks"


def test_load_settings_rejects_invalid_input_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FRTB_LLM_SKIP_DOTENV", "1")
    monkeypatch.setenv("FRTB_LLM_INPUT_MODE", "bad-mode")

    with pytest.raises(ValueError, match="FRTB_LLM_INPUT_MODE"):
        load_settings()


def test_load_settings_rejects_invalid_orchestrator(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FRTB_LLM_SKIP_DOTENV", "1")
    monkeypatch.setenv("FRTB_LLM_ORCHESTRATOR", "adk")

    with pytest.raises(ValueError, match="FRTB_LLM_ORCHESTRATOR"):
        load_settings()
