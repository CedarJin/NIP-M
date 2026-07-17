"""T7 classify_ingredient_role — baseline implementation."""

from __future__ import annotations

from typing import TYPE_CHECKING

from nip_m.models.ingredient_intent import IngredientIntent
from nip_m.models.shared import ToolContext
from nip_m.models.tool_result import ToolResult
from nip_m.tools.classify_ingredient_role.contract import Output, RolePolicy
from nip_m.tools.common import ok_result

if TYPE_CHECKING:
    from nip_m.tools.classify_ingredient_role.contract import Input

_ROLES = {
    "fortificant": {
        "mass_balance_policy": "count_toward_total",
        "nutrient_policy": "directional_constraint",
        "slack_policy": "tight",
    },
    "additive": {
        "mass_balance_policy": "count_toward_total",
        "nutrient_policy": "negligible",
        "slack_policy": "loose",
    },
    "base_ingredient": {
        "mass_balance_policy": "count_toward_total",
        "nutrient_policy": "full_profile",
        "slack_policy": "medium",
    },
    "fat": {
        "mass_balance_policy": "count_toward_total",
        "nutrient_policy": "full_profile",
        "slack_policy": "medium",
    },
    "sweetener": {
        "mass_balance_policy": "count_toward_total",
        "nutrient_policy": "carbohydrate_focus",
        "slack_policy": "medium",
    },
    "leavening": {
        "mass_balance_policy": "count_toward_total",
        "nutrient_policy": "negligible",
        "slack_policy": "loose",
    },
    "flavoring": {
        "mass_balance_policy": "count_toward_total",
        "nutrient_policy": "negligible",
        "slack_policy": "loose",
    },
    "water": {
        "mass_balance_policy": "count_water_once",
        "nutrient_policy": "negligible",
        "slack_policy": "loose",
    },
    "processing_aid_or_uncertain": {
        "mass_balance_policy": "exclude_or_trace",
        "nutrient_policy": "negligible",
        "slack_policy": "loose",
    },
}

_CHEMICAL_PATTERNS = ("bicarbonate", "phosphate", "sulfate", "chloride", "citrate")
_VITAMIN_MINERAL_PATTERNS = (
    "vitamin",
    "mineral",
    "iron",
    "calcium",
    "zinc",
    "potassium",
    "magnesium",
)
_ADDITIVE_PATTERNS = ("lecithin", "gum", "carrageenan", "monoglyceride", "diglyceride")


_CONCEPT_ROLES = {
    "water": "water",
    "sucrose": "sweetener",
    "sodium_chloride": "flavoring",
    "canola_oil": "fat",
    "vegetable_oil": "fat",
    "bakers_yeast": "leavening",
    "vitamin_d": "fortificant",
    "calcium_carbonate": "fortificant",
}


def classify(intent: IngredientIntent) -> tuple[str, RolePolicy]:
    text = (intent.canonical_concept or "").lower()
    if intent.canonical_concept in _CONCEPT_ROLES:
        role = _CONCEPT_ROLES[intent.canonical_concept]
        return role, RolePolicy(**_ROLES[role])
    if text == "water":
        return "water", RolePolicy(**_ROLES["water"])

    if any(p in text for p in _VITAMIN_MINERAL_PATTERNS):
        return "fortificant", RolePolicy(**_ROLES["fortificant"])

    if any(p in text for p in _CHEMICAL_PATTERNS):
        # Avoid misclassifying calcium-set tofu as fortificant.
        if "tofu" in text:
            return "base_ingredient", RolePolicy(**_ROLES["base_ingredient"])
        return "additive", RolePolicy(**_ROLES["additive"])

    if any(p in text for p in _ADDITIVE_PATTERNS):
        return "additive", RolePolicy(**_ROLES["additive"])

    if "oil" in text or "fat" in text:
        return "fat", RolePolicy(**_ROLES["fat"])

    if "sugar" in text or "honey" in text or "syrup" in text:
        return "sweetener", RolePolicy(**_ROLES["sweetener"])

    if "yeast" in text or "baking soda" in text or "baking powder" in text:
        return "leavening", RolePolicy(**_ROLES["leavening"])

    if "salt" in text or "spice" in text or "flavor" in text:
        return "flavoring", RolePolicy(**_ROLES["flavoring"])

    if intent.canonical_concept:
        return "base_ingredient", RolePolicy(**_ROLES["base_ingredient"])

    return "processing_aid_or_uncertain", RolePolicy(**_ROLES["processing_aid_or_uncertain"])


def run(input: Input, ctx: ToolContext) -> ToolResult:
    role, policies = classify(input.intent)
    output = Output(node_id=input.intent.node_id, role=role, policies=policies)
    return ok_result("classify_ingredient_role", input.model_dump(), ctx, output.model_dump())
