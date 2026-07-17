"""Shared pytest fixtures for NIP-M."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from nip_m.evidence_store.store import reset_memory_store
from nip_m.models.shared import ToolContext

REPO_ROOT = Path(__file__).resolve().parent.parent
REF_CASES_DIR = REPO_ROOT / "examples" / "reference_cases"


def load_reference_cases() -> list[dict[str, Any]]:
    cases = []
    for path in sorted(REF_CASES_DIR.glob("case_*.json")):
        cases.append(json.loads(path.read_text(encoding="utf-8")))
    return cases


@pytest.fixture(autouse=True)
def _reset_evidence_store_between_tests() -> None:
    reset_memory_store()


@pytest.fixture
def tool_context() -> ToolContext:
    return ToolContext(trace_id="test-trace-001")


@pytest.fixture
def reference_cases() -> list[dict[str, Any]]:
    return load_reference_cases()


@pytest.fixture
def sample_product_input() -> dict[str, Any]:
    return {
        "product_name": "Test Bread",
        "category": "bread",
        "ingredient_text": "INGREDIENTS: WATER, WHOLE WHEAT FLOUR, YEAST, SALT.",
        "serving_size_text": "1 slice (38g)",
    }
