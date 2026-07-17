"""T9 resolve_label_constraints — contract."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from nip_m.models.ingredient_intent import IngredientIntent
from nip_m.models.ingredient_tree import IngredientTree
from nip_m.models.product_context import ProductContext
from nip_m.models.shared import ToolContext
from nip_m.models.tool_result import ToolResult


class Input(BaseModel):
    """T9 input is a product context."""

    model_config = ConfigDict(extra="ignore")

    product_context: ProductContext
    ingredient_tree: IngredientTree | None = None
    intents: list[IngredientIntent] = Field(default_factory=list)


class Output(BaseModel):
    """Constraint package."""

    model_config = ConfigDict(extra="ignore")

    constraints: list[dict]


OUTPUT_SCHEMA = "ToolResult"


def run(input: Input, ctx: ToolContext) -> ToolResult:
    from nip_m.tools.resolve_label_constraints.baseline import run as _run

    return _run(input, ctx)
