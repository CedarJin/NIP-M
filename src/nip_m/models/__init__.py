"""NIP-M Pydantic models and schema registry."""

from pydantic import BaseModel

from nip_m.models.food_candidate_set import FoodCandidateSet
from nip_m.models.ingredient_intent import IngredientIntent
from nip_m.models.ingredient_tree import IngredientTree
from nip_m.models.mapped_ingredient_graph import MappedIngredientGraph
from nip_m.models.product_context import ProductContext
from nip_m.models.tool_result import ToolResult

__version__ = "0.6.0"

SCHEMAS: dict[str, type[BaseModel]] = {
    "ProductContext": ProductContext,
    "IngredientTree": IngredientTree,
    "IngredientIntent": IngredientIntent,
    "FoodCandidateSet": FoodCandidateSet,
    "MappedIngredientGraph": MappedIngredientGraph,
    "ToolResult": ToolResult,
}

__all__ = [
    "__version__",
    "SCHEMAS",
    "ProductContext",
    "IngredientTree",
    "IngredientIntent",
    "FoodCandidateSet",
    "MappedIngredientGraph",
    "ToolResult",
]
