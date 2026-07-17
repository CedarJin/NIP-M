"""T4 interpret_ingredient — contract."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from nip_m.models.ingredient_intent import IngredientIntent
from nip_m.models.ingredient_tree import IngredientTree
from nip_m.models.shared import ToolContext
from nip_m.models.tool_result import ToolResult


class Input(BaseModel):
    """T4 input is an ingredient tree; output is one intent per node."""

    model_config = ConfigDict(extra="ignore")

    tree: IngredientTree


class Output(BaseModel):
    """Collection of ingredient intents."""

    model_config = ConfigDict(extra="ignore")

    intents: list[IngredientIntent]


OUTPUT_SCHEMA = "IngredientIntent"


def run(input: Input, ctx: ToolContext) -> ToolResult:
    from nip_m.tools.interpret_ingredient.baseline import run as _run

    return _run(input, ctx)
