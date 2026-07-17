"""Orchestration and expert-review routing helpers."""

from __future__ import annotations

from nip_m.models.tool_result import ToolResult
from nip_m.policies_loader import load_orchestration


def escalation_triggers() -> set[str]:
    policy = load_orchestration()
    routing = policy.get("routing", {}).get("abstain_to_expert_review", {})
    return set(routing.get("triggers", []))


def should_recommend_expert_review(result: ToolResult) -> bool:
    """Return True when a tool result should route to T11 per orchestration policy."""
    policy = load_orchestration()
    routing = policy.get("routing", {}).get("abstain_to_expert_review", {})
    if not routing.get("enabled", True):
        return False
    if result.recommended_next_tool == routing.get("recommended_tool", "record_expert_review"):
        return True
    triggers = escalation_triggers()
    return any(error.code in triggers for error in result.errors)


def mapper_confidence_threshold() -> float:
    policy = load_orchestration()
    return float(policy.get("thresholds", {}).get("mapper_confidence_min", 0.45))
