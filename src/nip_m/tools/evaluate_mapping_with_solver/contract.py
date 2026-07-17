"""T10 evaluate_mapping_with_solver — contract."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from nip_m.models.mapped_ingredient_graph import MappedIngredientGraph
from nip_m.models.shared import ToolContext
from nip_m.models.tool_result import ToolResult


class Input(BaseModel):
    """T10 input is a mapped ingredient graph."""

    model_config = ConfigDict(extra="ignore")

    graph: MappedIngredientGraph
    max_iterations: int = 3
    max_combinations: int = 100
    max_nodes_remapped_per_iteration: int = 2


class Output(BaseModel):
    """Solver evaluation output."""

    model_config = ConfigDict(extra="ignore")

    status: str
    point_solution: dict | None = None
    bounds_solution: dict | None = None
    tolerance_budget_usage: float = 0.0
    implicated_nodes: list[str] = []
    mapping_feedback: dict | None = None


OUTPUT_SCHEMA = "ToolResult"


def run(input: Input, ctx: ToolContext) -> ToolResult:
    from nip_m.tools.evaluate_mapping_with_solver.baseline import run as _run

    return _run(input, ctx)
