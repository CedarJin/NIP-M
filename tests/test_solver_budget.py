"""Solver budget enforcement tests."""

from __future__ import annotations

from nip_m.adapters.solvers.nusol_t.adapter import attach_constraints
from nip_m.evidence_store.loader import bridge_entry
from nip_m.models.food_candidate_set import FoodCandidate
from nip_m.models.ingredient_intent import IngredientIntent
from nip_m.models.mapped_ingredient_graph import MappedIngredientGraph, SelectedCandidate
from nip_m.models.product_context import ProductContext
from nip_m.models.shared import BasisEnum, DeclaredValue, ToolContext, UnitEnum
from nip_m.tools.evaluate_mapping_with_solver.contract import Input, run
from nip_m.tools.resolve_label_constraints.contract import Input as T9Input
from nip_m.tools.resolve_label_constraints.contract import run as t9_run


def _mapped_graph(tool_context: ToolContext) -> MappedIngredientGraph:
    bridge = bridge_entry("water")
    assert bridge is not None
    product = ProductContext(
        product_name="Test",
        declared_values=[
            DeclaredValue(value=10.0, unit=UnitEnum.KCAL, basis=BasisEnum.PER_SERVING),
        ],
    )
    t9 = t9_run(T9Input(product_context=product), tool_context)
    graph = MappedIngredientGraph(
        product_context=product,
        intents=[IngredientIntent(node_id="ing_000", canonical_concept="water")],
        selections=[
            SelectedCandidate(
                node_id="ing_000",
                candidate_id="cand_001",
                candidate=FoodCandidate(
                    candidate_id="cand_001",
                    database="fdc",
                    record_id=bridge["record_id"],
                    description=bridge["description"],
                    data_type=bridge["data_type"],
                    snapshot_hash=bridge["snapshot_hash"],
                    release=bridge["release"],
                ),
            )
        ],
    )
    return attach_constraints(graph, t9.output["constraints"])


def test_budget_limits_respected(tool_context: ToolContext) -> None:
    graph = _mapped_graph(tool_context)
    result = run(
        Input(graph=graph, max_iterations=3, max_combinations=100),
        tool_context,
    )
    assert result.status == "success"
    assert result.output["tolerance_budget_usage"] <= 1.0
    assert result.output["combinations_tested"] <= 100


def test_abstain_when_no_selections(tool_context: ToolContext) -> None:
    graph = MappedIngredientGraph(product_context=ProductContext(product_name="Test"))
    result = run(Input(graph=graph), tool_context)
    assert result.status == "abstain"
    assert result.recommended_next_tool == "record_expert_review"
