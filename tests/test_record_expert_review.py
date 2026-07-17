"""Expert review (T11) and promotion workflow tests."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, cast

import pytest

from nip_m.evidence_store.adjudication import complete_promotion_workflow
from nip_m.evidence_store.constants import EVIDENCE_SCOPES, PROMOTION_TARGETS
from nip_m.evidence_store.store import get_evidence_store
from nip_m.models.shared import ToolContext
from nip_m.tools.record_expert_review.contract import Input as T11Input
from nip_m.tools.record_expert_review.contract import run as t11_run

REPO_ROOT = Path(__file__).resolve().parent.parent
EXAMPLES_DIR = REPO_ROOT / "examples" / "expert_reviews"


def _load_example(scope: str) -> dict[str, Any]:
    return cast(
        dict[str, Any], json.loads((EXAMPLES_DIR / f"{scope}.json").read_text(encoding="utf-8"))
    )


@pytest.mark.parametrize("scope", EVIDENCE_SCOPES)
def test_t11_records_each_scope(scope: str, tool_context: ToolContext) -> None:
    payload = _load_example(scope)
    result = t11_run(T11Input.model_validate(payload), tool_context)
    assert result.is_ok
    assert result.output["review_id"].startswith("rev_")
    assert result.output["duplicate"] is False
    assert result.output["trace_id"] == payload["trace_id"]


@pytest.mark.parametrize("scope", EVIDENCE_SCOPES)
def test_full_promotion_workflow_per_scope(scope: str, tool_context: ToolContext) -> None:
    payload = _load_example(scope)
    result = t11_run(T11Input.model_validate(payload), tool_context)
    assert result.is_ok
    promotion = complete_promotion_workflow(
        result.output["review_id"],
        lead_reviewer="lead.reviewer@nip-m.local",
    )
    assert promotion["target_asset"] == PROMOTION_TARGETS[scope]
    assert promotion["promotion_status"] == "queued"
    updated = get_evidence_store().get_review(result.output["review_id"])
    assert updated is not None
    assert updated["adjudication_status"] == "promoted"


def test_t11_idempotent_duplicate(tool_context: ToolContext) -> None:
    payload = _load_example("semantic_mapping")
    first = t11_run(T11Input.model_validate(payload), tool_context)
    second = t11_run(T11Input.model_validate(payload), tool_context)
    assert first.is_ok and second.is_ok
    assert first.output["review_id"] == second.output["review_id"]
    assert second.output["duplicate"] is True


def test_t11_rejects_invalid_scope(tool_context: ToolContext) -> None:
    payload = _load_example("semantic_mapping")
    payload["evidence_scope"] = "unknown_scope"
    result = t11_run(T11Input.model_validate(payload), tool_context)
    assert result.status == "error"
    assert result.errors[0].code == "EXPERT_REVIEW_VALIDATION_FAILED"


def test_promotion_requires_approval(tool_context: ToolContext) -> None:
    payload = _load_example("database_proxy")
    result = t11_run(T11Input.model_validate(payload), tool_context)
    assert result.is_ok
    from nip_m.evidence_store.promotion import promote_review

    with pytest.raises(ValueError, match="approved"):
        promote_review(result.output["review_id"], approved_by="lead.reviewer@nip-m.local")
