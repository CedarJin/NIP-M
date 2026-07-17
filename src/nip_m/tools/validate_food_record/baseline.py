"""T6 validate_food_record — baseline implementation."""

from __future__ import annotations

from typing import TYPE_CHECKING

from nip_m.adapters.databases.fdc import get_fdc_adapter
from nip_m.models.food_candidate_set import FoodCandidate, FoodCandidateSet
from nip_m.models.shared import ToolContext
from nip_m.models.tool_result import ToolError, ToolResult
from nip_m.policies_loader import load_candidate_source_policy
from nip_m.tools.common import ok_result, partial_result

if TYPE_CHECKING:
    from nip_m.tools.validate_food_record.contract import Input


def _validate_candidate(
    cand: FoodCandidate,
    allowed_types: list[str],
) -> tuple[FoodCandidate | None, ToolError | None]:
    adapter = get_fdc_adapter()
    result = adapter.validate_record(cand.record_id, cand.release)
    if not result.get("valid"):
        return None, ToolError(
            code="RECORD_VALIDATION_FAILED",
            message=f"Record {cand.record_id} failed adapter validation.",
            detail={"reason": result.get("reason"), "candidate_id": cand.candidate_id},
        )
    if cand.data_type and cand.data_type not in allowed_types:
        return None, ToolError(
            code="RECORD_VALIDATION_FAILED",
            message=f"Data type {cand.data_type} not in allowed list.",
            detail={"candidate_id": cand.candidate_id},
        )
    if cand.snapshot_hash and cand.snapshot_hash != result["snapshot_hash"]:
        return None, ToolError(
            code="RECORD_VALIDATION_FAILED",
            message="snapshot_hash mismatch against frozen release.",
            detail={"candidate_id": cand.candidate_id},
        )
    validated = cand.model_copy(
        update={
            "description": result["description"],
            "data_type": result["data_type"],
            "snapshot_hash": result["snapshot_hash"],
            "release": result["release"],
        }
    )
    return validated, None


def run(input: Input, ctx: ToolContext) -> ToolResult:
    policy = load_candidate_source_policy()
    allowed = input.allowed_data_types or policy.get(
        "default_allowed_data_types",
        ["Foundation", "SR Legacy"],
    )
    issues: list[ToolError] = []
    validated: list[FoodCandidate] = []
    for cand in input.candidate_set.candidates:
        if not cand.record_id:
            issues.append(
                ToolError(
                    code="RECORD_VALIDATION_FAILED",
                    message="Candidate missing record_id.",
                    detail={"candidate_id": cand.candidate_id},
                )
            )
            continue
        item, error = _validate_candidate(cand, allowed)
        if error is not None:
            issues.append(error)
            continue
        assert item is not None
        validated.append(item)

    result = FoodCandidateSet(
        node_id=input.candidate_set.node_id,
        intent_id=input.candidate_set.intent_id,
        candidates=validated,
        provenance=ctx.provenance,
    )
    output = result.model_dump()
    if issues:
        return partial_result("validate_food_record", input.model_dump(), ctx, output, issues)
    return ok_result("validate_food_record", input.model_dump(), ctx, output)
