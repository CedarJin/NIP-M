"""T7 classify_ingredient_role tests."""

from __future__ import annotations

import pytest

from nip_m.models.ingredient_intent import IngredientIntent
from nip_m.models.shared import ToolContext
from nip_m.tools.classify_ingredient_role.contract import Input, run


@pytest.mark.parametrize(
    ("concept", "expected_role"),
    [
        ("water", "water"),
        ("vitamin_d", "fortificant"),
        ("calcium_carbonate", "fortificant"),
        ("canola_oil", "fat"),
        ("sucrose", "sweetener"),
        ("bakers_yeast", "leavening"),
        ("sodium_chloride", "flavoring"),
    ],
)
def test_role_classification(
    concept: str,
    expected_role: str,
    tool_context: ToolContext,
) -> None:
    intent = IngredientIntent(node_id="ing_001", canonical_concept=concept)
    result = run(Input(intent=intent), tool_context)
    assert result.is_ok
    assert result.output["role"] == expected_role
    assert result.output["policies"]["mass_balance_policy"]


def test_calcium_set_tofu_not_misclassified_as_fortificant(tool_context: ToolContext) -> None:
    intent = IngredientIntent(
        node_id="ing_001",
        canonical_concept="tofu",
        query_hints={"source_text": "calcium-set tofu"},
    )
    result = run(Input(intent=intent), tool_context)
    assert result.output["role"] != "fortificant"
