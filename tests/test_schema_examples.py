"""Schema example validation tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import BaseModel

from nip_m.models import SCHEMAS

REPO_ROOT = Path(__file__).resolve().parent.parent
SCHEMAS_DIR = REPO_ROOT / "schemas"
EXAMPLES_DIR = REPO_ROOT / "examples"


@pytest.mark.parametrize("name, model_cls", list(SCHEMAS.items()))
def test_schema_export_exists(name: str, model_cls: type[BaseModel]) -> None:
    path = SCHEMAS_DIR / f"{name}@0.6.0.schema.json"
    assert path.is_file(), f"Missing schema export: {path}"


@pytest.mark.parametrize("name, model_cls", list(SCHEMAS.items()))
def test_schema_export_matches_model(name: str, model_cls: type[BaseModel]) -> None:
    path = SCHEMAS_DIR / f"{name}@0.6.0.schema.json"
    exported = json.loads(path.read_text(encoding="utf-8"))
    generated = model_cls.model_json_schema()
    # Compare excluding the injected $comment.
    exported.pop("$comment", None)
    generated.pop("$comment", None)
    assert exported == generated


def test_reference_cases_valid_json() -> None:
    for path in sorted((EXAMPLES_DIR / "reference_cases").glob("case_*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        assert "case_id" in data
        assert "raw_text" in data
