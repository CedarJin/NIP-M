"""T5 search_food_database — contract."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from nip_m.models.food_candidate_set import FoodCandidateSet
from nip_m.models.ingredient_intent import IngredientIntent
from nip_m.models.shared import ToolContext
from nip_m.models.tool_result import ToolResult


class Input(BaseModel):
    """T5 input is an ingredient intent."""

    model_config = ConfigDict(extra="ignore")

    intent: IngredientIntent
    top_k: int = 20


class Output(FoodCandidateSet):
    """Candidate set."""


OUTPUT_SCHEMA = "FoodCandidateSet"


def run(input: Input, ctx: ToolContext) -> ToolResult:
    from nip_m.tools.search_food_database.baseline import run as _run

    return _run(input, ctx)
