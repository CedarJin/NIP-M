"""T11 record_expert_review — contract."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from nip_m.models.shared import ToolContext
from nip_m.models.tool_result import ToolResult


class Input(BaseModel):
    """T11 input is an expert review record."""

    model_config = ConfigDict(extra="ignore")

    trace_id: str
    reviewed_object: dict[str, Any]
    decision: str
    rationale: str
    evidence_scope: str  # one of 6 categories
    reviewer: str
    adjudication_status: str = "pending"


class Output(BaseModel):
    """Stored expert review record."""

    model_config = ConfigDict(extra="ignore")

    review_id: str
    trace_id: str
    decision: str
    recorded_at: datetime = Field(default_factory=datetime.utcnow)
    duplicate: bool = False


OUTPUT_SCHEMA = "ExpertReviewRecord"


def run(input: Input, ctx: ToolContext) -> ToolResult:
    from nip_m.tools.record_expert_review.baseline import run as _run

    return _run(input, ctx)
