"""T1 normalize_product_context — contract."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from nip_m.models.product_context import ProductContext
from nip_m.models.shared import DeclaredValue, ToolContext
from nip_m.models.tool_result import ToolResult


class Input(BaseModel):
    """Raw product context input."""

    model_config = ConfigDict(extra="ignore")

    product_name: str | None = None
    brand: str | None = None
    category: str | None = None
    ingredient_text: str | None = None
    declared_panel: list[DeclaredValue] = Field(default_factory=list)
    serving_size_text: str = ""
    servings_per_container: float | None = None
    image_refs: list[str] = Field(default_factory=list)


class Output(ProductContext):
    """Normalized product context output."""


OUTPUT_SCHEMA = "ProductContext"


def run(input: Input, ctx: ToolContext) -> ToolResult:
    from nip_m.tools.normalize_product_context.baseline import run as _run

    return _run(input, ctx)
