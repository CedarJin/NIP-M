"""T4 interpret_ingredient tests."""

from __future__ import annotations

from nip_m.evidence_store.loader import load_food_form_rules
from nip_m.models.shared import ToolContext
from nip_m.tools.interpret_ingredient.contract import Input, run
from nip_m.tools.parse_ingredient_label.baseline import parse_text


def test_food_form_rules_at_least_fifty() -> None:
    assert len(load_food_form_rules()) >= 50


def test_interpret_resolves_common_concepts(tool_context: ToolContext) -> None:
    tree = parse_text("INGREDIENTS: WATER, WHOLE WHEAT FLOUR, SALT.")
    result = run(Input(tree=tree), tool_context)
    assert result.is_ok
    concepts = {item["canonical_concept"] for item in result.output["intents"]}
    assert "water" in concepts
    assert "wheat_flour" in concepts
    assert "sodium_chloride" in concepts


def test_unresolved_concept_is_not_guessed(tool_context: ToolContext) -> None:
    tree = parse_text("INGREDIENTS: UNOBTANIUM EXTRACT.")
    result = run(Input(tree=tree), tool_context)
    assert result.is_ok
    intent = result.output["intents"][0]
    assert intent["canonical_concept"] is None
    assert "canonical_concept" in intent["unresolved_attributes"]
