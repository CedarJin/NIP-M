"""Orchestration routing tests."""

from __future__ import annotations

from nip_m.models.shared import StatusEnum
from nip_m.models.tool_result import ToolError, ToolResult
from nip_m.orchestration.routing import escalation_triggers, should_recommend_expert_review


def test_escalation_triggers_loaded() -> None:
    triggers = escalation_triggers()
    assert "SOLVER_BUDGET_EXHAUSTED" in triggers
    assert "SEARCH_NO_CANDIDATES" in triggers


def test_should_recommend_on_abstain_code() -> None:
    result = ToolResult(
        status=StatusEnum.ABSTAIN,
        errors=[ToolError(code="SOLVER_BUDGET_EXHAUSTED", message="budget")],
        recommended_next_tool="record_expert_review",
    )
    assert should_recommend_expert_review(result)


def test_should_not_recommend_on_success() -> None:
    result = ToolResult(status=StatusEnum.SUCCESS, output={"ok": True})
    assert not should_recommend_expert_review(result)
