"""T2 parse_ingredient_label — contract."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from nip_m.models.ingredient_tree import IngredientTree
from nip_m.models.product_context import ProductContext
from nip_m.models.shared import ToolContext
from nip_m.models.tool_result import ToolResult


class Input(BaseModel):
    """T2 input is a normalized product context."""

    model_config = ConfigDict(extra="ignore")

    product_context: ProductContext


class Output(IngredientTree):
    """Parsed ingredient tree."""


OUTPUT_SCHEMA = "IngredientTree"


def run(input: Input, ctx: ToolContext) -> ToolResult:
    from nip_m.tools.parse_ingredient_label.baseline import run as _run

    return _run(input, ctx)
