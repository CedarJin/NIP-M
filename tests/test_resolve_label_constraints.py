"""T9 resolve_label_constraints tests."""

from __future__ import annotations

from nip_m.models.ingredient_intent import IngredientIntent
from nip_m.models.product_context import ProductContext
from nip_m.models.shared import BasisEnum, DeclaredValue, ToolContext, UnitEnum
from nip_m.tools.parse_ingredient_label.baseline import parse_text
from nip_m.tools.resolve_label_constraints.contract import Input, run


def test_three_layers_are_separated(tool_context: ToolContext) -> None:
    product = ProductContext(
        declared_values=[
            DeclaredValue(value=120, unit=UnitEnum.KCAL, basis=BasisEnum.PER_SERVING),
            DeclaredValue(value=4, unit=UnitEnum.G, basis=BasisEnum.PER_SERVING),
        ]
    )
    result = run(Input(product_context=product), tool_context)
    assert result.is_ok
    kinds = {item["kind"] for item in result.output["constraints"]}
    assert "rounding" in kinds
    assert "regulatory_tolerance" in kinds
    assert "model_slack" in kinds


def test_fortificant_direction_is_at_least(tool_context: ToolContext) -> None:
    product = ProductContext(
        declared_values=[
            DeclaredValue(value=2.5, unit=UnitEnum.MCG, basis=BasisEnum.PER_SERVING),
        ]
    )
    intents = [IngredientIntent(node_id="ing_003", canonical_concept="vitamin_d")]
    result = run(Input(product_context=product, intents=intents), tool_context)
    assert result.is_ok
    regulatory = [
        item
        for item in result.output["constraints"]
        if item["kind"] == "regulatory_tolerance" and item.get("direction") == "at_least"
    ]
    assert regulatory


def test_two_percent_group_emits_percentage_constraint(tool_context: ToolContext) -> None:
    tree = parse_text("INGREDIENTS: OATS, WATER. CONTAINS 2% OR LESS OF: SALT, CALCIUM CARBONATE.")
    product = ProductContext(
        declared_values=[DeclaredValue(value=100, unit=UnitEnum.KCAL, basis=BasisEnum.PER_SERVING)]
    )
    result = run(Input(product_context=product, ingredient_tree=tree), tool_context)
    assert result.is_ok
    percentage = [item for item in result.output["constraints"] if item["kind"] == "percentage"]
    assert percentage
    assert percentage[0]["rule_id"] == "US_FDA_LOWAMOUNT_DECLARATION_V1"
