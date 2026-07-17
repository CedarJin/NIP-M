"""T6 validate_food_record — contract."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from nip_m.models.food_candidate_set import FoodCandidateSet
from nip_m.models.shared import ToolContext
from nip_m.models.tool_result import ToolResult


class Input(BaseModel):
    """T6 input is a candidate set."""

    model_config = ConfigDict(extra="ignore")

    candidate_set: FoodCandidateSet
    allowed_data_types: list[str] | None = None


class Output(FoodCandidateSet):
    """Validated candidate set."""


OUTPUT_SCHEMA = "FoodCandidateSet"


def run(input: Input, ctx: ToolContext) -> ToolResult:
    from nip_m.tools.validate_food_record.baseline import run as _run

    return _run(input, ctx)
