from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Iterable

from pydantic import BaseModel


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def stable_json(data: object) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True)


def model_to_dict(model: BaseModel) -> dict:
    return model.model_dump(mode="json", exclude_none=False)


def write_json(path: Path, data: BaseModel | dict | list) -> None:
    ensure_dir(path.parent)
    payload = model_to_dict(data) if isinstance(data, BaseModel) else data
    path.write_text(stable_json(payload) + "\n", encoding="utf-8")


def write_jsonl(path: Path, rows: Iterable[BaseModel | dict]) -> None:
    ensure_dir(path.parent)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            payload = model_to_dict(row) if isinstance(row, BaseModel) else row
            handle.write(json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n")


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def clean_output(output: Path) -> None:
    if not output.exists():
        return
    for child in output.iterdir():
        if child.is_dir():
            clean_output(child)
            child.rmdir()
        else:
            child.unlink()
