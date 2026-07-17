"""End-to-end pipeline tests."""

from __future__ import annotations

from nip_m.models.food_candidate_set import FoodCandidateSet
from nip_m.models.shared import ToolContext
from nip_m.tools.classify_ingredient_role.contract import Input as T7Input
from nip_m.tools.classify_ingredient_role.contract import run as t7_run
from nip_m.tools.interpret_ingredient.contract import Input as T4Input
from nip_m.tools.interpret_ingredient.contract import run as t4_run
from nip_m.tools.normalize_product_context.contract import Input as T1Input
from nip_m.tools.normalize_product_context.contract import run as t1_run
from nip_m.tools.parse_ingredient_label.contract import Input as T2Input
from nip_m.tools.parse_ingredient_label.contract import run as t2_run
from nip_m.tools.search_food_database.contract import Input as T5Input
from nip_m.tools.search_food_database.contract import run as t5_run
from nip_m.tools.select_nutrient_proxy.contract import Input as T8Input
from nip_m.tools.select_nutrient_proxy.contract import run as t8_run
from nip_m.tools.validate_food_record.contract import Input as T6Input
from nip_m.tools.validate_food_record.contract import run as t6_run
from nip_m.tools.validate_ingredient_tree.contract import Input as T3Input
from nip_m.tools.validate_ingredient_tree.contract import run as t3_run


def test_fast_path_pipeline(tool_context: ToolContext) -> None:
    # T1
    t1_result = t1_run(
        T1Input(
            product_name="Test Bread",
            category="bread",
            ingredient_text="INGREDIENTS: WATER, WHOLE WHEAT FLOUR, YEAST, SALT.",
            serving_size_text="1 slice (38g)",
        ),
        tool_context,
    )
    assert t1_result.is_ok
    product = t1_result.output
    assert product["ingredient_text"] is not None

    # T2
    t2_result = t2_run(T2Input(product_context=product), tool_context)
    assert t2_result.is_ok
    tree = t2_result.output
    assert len(tree["nodes"]) == 4

    # T3
    t3_result = t3_run(T3Input(tree=tree), tool_context)
    assert t3_result.is_ok

    # T4
    t4_result = t4_run(T4Input(tree=tree), tool_context)
    assert t4_result.is_ok
    intents = t4_result.output["intents"]
    assert len(intents) == 4

    # T5
    water_intent = next(i for i in intents if i["canonical_concept"] == "water")
    t5_result = t5_run(T5Input(intent=water_intent), tool_context)
    assert t5_result.is_ok
    assert len(t5_result.output["candidates"]) >= 1


def test_mapper_path_through_t8(tool_context: ToolContext) -> None:
    t1_result = t1_run(
        T1Input(
            product_name="Test Bread",
            category="bread",
            ingredient_text="INGREDIENTS: WATER, WHOLE WHEAT FLOUR, YEAST, SALT.",
            serving_size_text="1 slice (38g)",
        ),
        tool_context,
    )
    t2_result = t2_run(T2Input(product_context=t1_result.output), tool_context)
    t3_result = t3_run(T3Input(tree=t2_result.output), tool_context)
    t4_result = t4_run(T4Input(tree=t2_result.output), tool_context)
    assert t1_result.is_ok and t2_result.is_ok and t3_result.is_ok and t4_result.is_ok

    for intent in t4_result.output["intents"]:
        if intent["canonical_concept"] is None:
            continue
        t5_result = t5_run(T5Input(intent=intent), tool_context)
        if not t5_result.is_ok:
            continue
        cs = FoodCandidateSet.model_validate(t5_result.output)
        t6_result = t6_run(T6Input(candidate_set=cs), tool_context)
        if t6_result.status != "success":
            continue
        validated = FoodCandidateSet.model_validate(t6_result.output)
        t7_result = t7_run(T7Input(intent=intent), tool_context)
        t8_result = t8_run(T8Input(candidate_set=validated), tool_context)
        assert t7_result.is_ok
        assert t8_result.is_ok
        return
    raise AssertionError("Expected at least one mapped ingredient to reach T8")


def test_no_silent_density_assumption(tool_context: ToolContext) -> None:
    t1_result = t1_run(
        T1Input(
            category="beverage",
            serving_size_text="1 cup (240mL)",
        ),
        tool_context,
    )
    assert t1_result.is_ok
    serving = t1_result.output["serving"]
    assert serving["density_source"] is not None
    assert serving["mass_resolution"] == "validated_category_density"
