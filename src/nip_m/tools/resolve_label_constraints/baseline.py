"""T9 resolve_label_constraints — baseline implementation."""

from __future__ import annotations

from typing import TYPE_CHECKING

from nip_m.models.shared import ToolContext
from nip_m.models.tool_result import ToolResult
from nip_m.tools.common import abstain_result, ok_result
from nip_m.tools.resolve_label_constraints.rules import resolve_constraints

if TYPE_CHECKING:
    from nip_m.tools.resolve_label_constraints.contract import Input


def run(input: Input, ctx: ToolContext) -> ToolResult:
    try:
        constraints = resolve_constraints(
            input.product_context,
            tree=input.ingredient_tree,
            intents=input.intents,
        )
        kinds = {item["kind"] for item in constraints}
        if (
            not {"rounding", "regulatory_tolerance", "model_slack"}.issubset(kinds)
            and input.product_context.declared_values
        ):
            return abstain_result(
                "resolve_label_constraints",
                input.model_dump(),
                ctx,
                code="CONSTRAINT_INTERPRETATION_AMBIGUOUS",
                message="Missing one or more required constraint layers.",
                recommended_next_tool="record_expert_review",
            )
        return ok_result(
            "resolve_label_constraints",
            input.model_dump(),
            ctx,
            {"constraints": constraints},
        )
    except Exception as exc:  # noqa: BLE001
        return abstain_result(
            "resolve_label_constraints",
            input.model_dump(),
            ctx,
            code="CONSTRAINT_INTERPRETATION_AMBIGUOUS",
            message=str(exc),
            recommended_next_tool="record_expert_review",
        )
