"""T8 select_nutrient_proxy — contract."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from nip_m.models.food_candidate_set import FoodCandidateSet
from nip_m.models.shared import ToolContext
from nip_m.models.tool_result import ToolResult


class Input(BaseModel):
    """T8 input is a validated candidate set."""

    model_config = ConfigDict(extra="ignore")

    candidate_set: FoodCandidateSet
    weights: dict[str, float] | None = None


class Output(BaseModel):
    """Selection output."""

    model_config = ConfigDict(extra="ignore")

    node_id: str
    selected_candidate_id: str | None
    score: float
    abstain: bool
    reason: str | None = None


OUTPUT_SCHEMA = "ToolResult"


def run(input: Input, ctx: ToolContext) -> ToolResult:
    from nip_m.tools.select_nutrient_proxy.baseline import run as _run

    return _run(input, ctx)
