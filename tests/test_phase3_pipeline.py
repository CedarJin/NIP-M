"""Phase 3 B3 pipeline tests."""

from __future__ import annotations

from nip_m.adapters.solvers.nusol_t.adapter import attach_constraints
from nip_m.evidence_store.loader import bridge_entry
from nip_m.models.food_candidate_set import FoodCandidate
from nip_m.models.mapped_ingredient_graph import MappedIngredientGraph, SelectedCandidate
from nip_m.models.shared import BasisEnum, DeclaredValue, ToolContext, UnitEnum
from nip_m.tools.evaluate_mapping_with_solver.contract import Input as T10Input
from nip_m.tools.evaluate_mapping_with_solver.contract import run as t10_run
from nip_m.tools.interpret_ingredient.contract import Input as T4Input
from nip_m.tools.interpret_ingredient.contract import run as t4_run
from nip_m.tools.normalize_product_context.contract import Input as T1Input
from nip_m.tools.normalize_product_context.contract import run as t1_run
from nip_m.tools.parse_ingredient_label.contract import Input as T2Input
from nip_m.tools.parse_ingredient_label.contract import run as t2_run
from nip_m.tools.resolve_label_constraints.contract import Input as T9Input
from nip_m.tools.resolve_label_constraints.contract import run as t9_run
from nip_m.tools.search_food_database.contract import Input as T5Input
from nip_m.tools.search_food_database.contract import run as t5_run
from nip_m.tools.validate_food_record.contract import Input as T6Input
from nip_m.tools.validate_food_record.contract import run as t6_run


def _candidate(concept_id: str, candidate_id: str) -> FoodCandidate:
    bridge = bridge_entry(concept_id)
    assert bridge is not None
    return FoodCandidate(
        candidate_id=candidate_id,
        database="fdc",
        record_id=bridge["record_id"],
        description=bridge["description"],
        data_type=bridge["data_type"],
        snapshot_hash=bridge["snapshot_hash"],
        release=bridge["release"],
        source_tier=1,
        scores={"name": 1.0},
    )


def test_b3_reference_pipeline_runs(tool_context: ToolContext) -> None:
    t1 = t1_run(
        T1Input(
            product_name="Test Bread",
            category="bread",
            ingredient_text="INGREDIENTS: WATER, WHOLE WHEAT FLOUR, YEAST, SALT.",
            serving_size_text="1 slice (38g)",
            declared_panel=[
                DeclaredValue(value=120, unit=UnitEnum.KCAL, basis=BasisEnum.PER_SERVING),
            ],
        ),
        tool_context,
    )
    t2 = t2_run(T2Input(product_context=t1.output), tool_context)
    t4 = t4_run(T4Input(tree=t2.output), tool_context)
    t9 = t9_run(
        T9Input(product_context=t1.output, ingredient_tree=t2.output, intents=t4.output["intents"]),
        tool_context,
    )
    assert t1.is_ok and t2.is_ok and t4.is_ok and t9.is_ok

    selections = []
    alternatives: dict[str, list[FoodCandidate]] = {}
    for intent in t4.output["intents"]:
        if not intent["canonical_concept"]:
            continue
        t5 = t5_run(T5Input(intent=intent), tool_context)
        assert t5.is_ok
        from nip_m.models.food_candidate_set import FoodCandidateSet

        cs = FoodCandidateSet.model_validate(t5.output)
        t6 = t6_run(T6Input(candidate_set=cs), tool_context)
        assert t6.status == "success"
        validated = FoodCandidateSet.model_validate(t6.output)
        top = validated.candidates[0]
        selections.append(
            SelectedCandidate(
                node_id=intent["node_id"],
                candidate_id=top.candidate_id,
                candidate=top,
            )
        )
        alternatives[intent["node_id"]] = validated.candidates[1:3]

    graph = attach_constraints(
        MappedIngredientGraph(
            product_context=t1.output,
            intents=t4.output["intents"],
            selections=selections,
            candidate_alternatives=alternatives,
        ),
        t9.output["constraints"],
    )
    t10 = t10_run(T10Input(graph=graph), tool_context)
    assert t10.status == "success"
    assert t10.output["point_solution"]
    assert t10.output["combinations_tested"] <= 100


def test_oat_milk_fortification_case(tool_context: ToolContext) -> None:
    t1 = t1_run(
        T1Input(
            product_name="Oat Milk",
            category="beverage",
            ingredient_text=(
                "INGREDIENTS: WATER, OATS, SUNFLOWER OIL, SALT. "
                "VITAMINS AND MINERALS: VITAMIN D, CALCIUM CARBONATE."
            ),
            serving_size_text="8 fl oz (240mL)",
            declared_panel=[
                DeclaredValue(value=45, unit=UnitEnum.KCAL, basis=BasisEnum.PER_SERVING),
                DeclaredValue(value=2.5, unit=UnitEnum.MCG, basis=BasisEnum.PER_SERVING),
            ],
        ),
        tool_context,
    )
    t2 = t2_run(T2Input(product_context=t1.output), tool_context)
    t4 = t4_run(T4Input(tree=t2.output), tool_context)
    t9 = t9_run(
        T9Input(product_context=t1.output, ingredient_tree=t2.output, intents=t4.output["intents"]),
        tool_context,
    )
    assert t9.is_ok
    fortificant = [c for c in t9.output["constraints"] if c["kind"] == "directional_nutrient"]
    assert fortificant

    selections = []
    for intent in t4.output["intents"]:
        concept = intent.get("canonical_concept")
        if concept is None:
            continue
        if concept not in {
            "water",
            "oats",
            "sunflower_oil",
            "sodium_chloride",
            "vitamin_d",
            "calcium_carbonate",
        }:
            continue
        t5 = t5_run(T5Input(intent=intent), tool_context)
        if not t5.is_ok:
            continue
        from nip_m.models.food_candidate_set import FoodCandidateSet

        cs = FoodCandidateSet.model_validate(t5.output)
        t6 = t6_run(T6Input(candidate_set=cs), tool_context)
        if t6.status != "success":
            continue
        top = FoodCandidateSet.model_validate(t6.output).candidates[0]
        selections.append(
            SelectedCandidate(
                node_id=intent["node_id"], candidate_id=top.candidate_id, candidate=top
            )
        )

    graph = attach_constraints(
        MappedIngredientGraph(
            product_context=t1.output,
            intents=t4.output["intents"],
            selections=selections,
        ),
        t9.output["constraints"],
    )
    t10 = t10_run(T10Input(graph=graph), tool_context)
    assert t10.status in {"success", "abstain"}
