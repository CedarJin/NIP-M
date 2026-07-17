"""Oscillation detection tests."""

from __future__ import annotations

from nip_m.models.mapped_ingredient_graph import MappedIngredientGraph
from nip_m.models.product_context import ProductContext
from nip_m.tools.evaluate_mapping_with_solver.baseline import detect_oscillation, evaluate


def test_empty_graph_abstains() -> None:
    graph = MappedIngredientGraph(product_context=ProductContext(product_name="Test"))
    result = evaluate(
        graph,
        max_iterations=3,
        max_combinations=100,
        max_nodes_remapped_per_iteration=2,
    )
    assert result["status"] == "abstain"


def test_history_window_a_b_a() -> None:
    history = [
        {"ing_000": "cand_a"},
        {"ing_000": "cand_b"},
        {"ing_000": "cand_a"},
    ]
    assert detect_oscillation(history, window=3)


def test_detect_oscillation_requires_three_states() -> None:
    history = [{"ing_000": "cand_a"}, {"ing_000": "cand_b"}]
    assert detect_oscillation(history, window=3) is False
