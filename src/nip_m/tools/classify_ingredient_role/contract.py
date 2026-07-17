"""T7 classify_ingredient_role — contract."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from nip_m.models.ingredient_intent import IngredientIntent
from nip_m.models.shared import ToolContext
from nip_m.models.tool_result import ToolResult


class Input(BaseModel):
    """T7 input is an ingredient intent."""

    model_config = ConfigDict(extra="ignore")

    intent: IngredientIntent


class RolePolicy(BaseModel):
    """Policy triple for a classified role."""

    model_config = ConfigDict(extra="ignore")

    mass_balance_policy: str
    nutrient_policy: str
    slack_policy: str


class Output(BaseModel):
    """Role classification output."""

    model_config = ConfigDict(extra="ignore")

    node_id: str
    role: str
    policies: RolePolicy


OUTPUT_SCHEMA = "ToolResult"


def run(input: Input, ctx: ToolContext) -> ToolResult:
    from nip_m.tools.classify_ingredient_role.baseline import run as _run

    return _run(input, ctx)
