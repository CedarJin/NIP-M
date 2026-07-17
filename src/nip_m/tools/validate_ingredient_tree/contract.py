"""T3 validate_ingredient_tree — contract."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from nip_m.models.ingredient_tree import IngredientTree
from nip_m.models.shared import ToolContext
from nip_m.models.tool_result import ToolResult


class Input(BaseModel):
    """T3 input is an ingredient tree."""

    model_config = ConfigDict(extra="ignore")

    tree: IngredientTree
    mode: str = "validate_single"  # validate_single | compare_candidates
    candidate_trees: list[IngredientTree] = Field(default_factory=list)


class Output(BaseModel):
    """Validation report."""

    model_config = ConfigDict(extra="ignore")

    valid: bool
    issues: list[dict] = []
    selected: list[str] = []
    unresolved: list[str] = []
    recommendation: str | None = None


OUTPUT_SCHEMA = "ToolResult"


def run(input: Input, ctx: ToolContext) -> ToolResult:
    from nip_m.tools.validate_ingredient_tree.baseline import run as _run

    return _run(input, ctx)
