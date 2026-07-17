"""Mapper baseline recall and selection tests."""

from __future__ import annotations

import pytest

from nip_m.evidence_store.loader import load_bridge_seed
from nip_m.models.ingredient_intent import IngredientIntent
from nip_m.models.shared import ToolContext
from nip_m.tools.search_food_database.contract import Input as T5Input
from nip_m.tools.search_food_database.contract import run as t5_run
from nip_m.tools.select_nutrient_proxy.contract import Input as T8Input
from nip_m.tools.select_nutrient_proxy.contract import run as t8_run
from nip_m.tools.validate_food_record.contract import Input as T6Input
from nip_m.tools.validate_food_record.contract import run as t6_run


@pytest.mark.parametrize(
    "concept_id",
    [
        "water",
        "sodium_chloride",
        "sucrose",
        "wheat_flour",
        "oats",
        "canola_oil",
        "fluid_milk",
        "bakers_yeast",
        "honey",
        "cocoa_powder",
    ],
)
def test_bridge_record_in_top20(concept_id: str, tool_context: ToolContext) -> None:
    bridge = load_bridge_seed()["bridges"][concept_id]
    intent = IngredientIntent(node_id="ing_001", canonical_concept=concept_id)
    t5_result = t5_run(T5Input(intent=intent, top_k=20), tool_context)
    assert t5_result.is_ok
    record_ids = [c["record_id"] for c in t5_result.output["candidates"]]
    assert bridge["record_id"] in record_ids


def test_mapper_pipeline_selects_bridge_proxy(tool_context: ToolContext) -> None:
    concept_id = "water"
    intent = IngredientIntent(node_id="ing_001", canonical_concept=concept_id)
    t5_result = t5_run(T5Input(intent=intent), tool_context)
    assert t5_result.is_ok
    from nip_m.models.food_candidate_set import FoodCandidateSet

    cs = FoodCandidateSet.model_validate(t5_result.output)
    t6_result = t6_run(T6Input(candidate_set=cs), tool_context)
    assert t6_result.status == "success"
    validated = FoodCandidateSet.model_validate(t6_result.output)
    t8_result = t8_run(T8Input(candidate_set=validated), tool_context)
    assert t8_result.is_ok
    assert t8_result.output["selected_candidate_id"].startswith("cand_")


def test_baseline_configs_frozen() -> None:
    from nip_m.evaluation.baselines import baseline_metadata, enabled_features

    meta = baseline_metadata()
    assert "B0" in meta["baselines"]
    assert enabled_features("B1") >= {"name", "taxonomy"}
