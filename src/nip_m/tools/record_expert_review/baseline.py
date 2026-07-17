"""T11 record_expert_review — baseline implementation."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

from nip_m.evidence_store.store import (
    get_evidence_store,
    new_review_id,
    validate_evidence_scope,
)
from nip_m.models.shared import ToolContext, compute_idempotency_key
from nip_m.models.tool_result import ToolResult
from nip_m.tools.common import error_result, ok_result

if TYPE_CHECKING:
    from nip_m.tools.record_expert_review.contract import Input


def run(input: Input, ctx: ToolContext) -> ToolResult:
    try:
        validate_evidence_scope(input.evidence_scope)
    except ValueError as exc:
        return error_result(
            "record_expert_review",
            input.model_dump(),
            ctx,
            code="EXPERT_REVIEW_VALIDATION_FAILED",
            message=str(exc),
        )

    store = get_evidence_store()
    provenance = ctx.provenance
    key = compute_idempotency_key("record_expert_review", input.model_dump(), provenance)
    existing = store.get_review_by_idempotency_key(key)
    if existing is not None:
        output = {
            "review_id": existing["review_id"],
            "trace_id": existing["trace_id"],
            "decision": existing["decision"],
            "recorded_at": existing["recorded_at"],
            "duplicate": True,
        }
        return ok_result("record_expert_review", input.model_dump(), ctx, output)

    review_id = new_review_id()
    record = {
        "review_id": review_id,
        "trace_id": input.trace_id,
        "decision": input.decision,
        "rationale": input.rationale,
        "evidence_scope": input.evidence_scope,
        "reviewer": input.reviewer,
        "adjudication_status": input.adjudication_status,
        "reviewed_object": input.reviewed_object,
        "recorded_at": datetime.now(UTC).isoformat(),
        "idempotency_key": key,
    }
    store.save_review(record)
    output = {
        "review_id": review_id,
        "trace_id": input.trace_id,
        "decision": input.decision,
        "recorded_at": record["recorded_at"],
        "duplicate": False,
    }
    return ok_result("record_expert_review", input.model_dump(), ctx, output)
