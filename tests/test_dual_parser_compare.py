"""Dual-parser compare smoke test.

Runs T2 baseline and the LLM adapter stub on the same input, then
feeds both trees into T3 compare_candidates to verify the dual-parser
pipeline produces a consumable comparison report.
"""

from __future__ import annotations

from nip_m.models.ingredient_tree import IngredientTree
from nip_m.models.product_context import ProductContext
from nip_m.models.shared import ToolContext
from nip_m.tools.parse_ingredient_label.adapters.llm import run as llm_run
from nip_m.tools.parse_ingredient_label.contract import Input as T2Input
from nip_m.tools.parse_ingredient_label.contract import run as t2_run
from nip_m.tools.validate_ingredient_tree.contract import Input as T3Input
from nip_m.tools.validate_ingredient_tree.contract import run as t3_run


def _product(text: str) -> ProductContext:
    return ProductContext(ingredient_text=text)


def test_dual_parser_produces_identical_trees_on_flat_label(
    tool_context: ToolContext,
) -> None:
    """Baseline and LLM stub should produce the same IngredientTree."""
    product = _product("INGREDIENTS: WATER, WHOLE WHEAT FLOUR, YEAST, SALT.")
    baseline_result = t2_run(T2Input(product_context=product), tool_context)
    llm_result = llm_run(product, tool_context)

    assert baseline_result.is_ok
    assert llm_result.is_ok

    baseline_tree = IngredientTree.model_validate(baseline_result.output)
    llm_tree = IngredientTree.model_validate(llm_result.output)

    assert len(baseline_tree.nodes) == len(llm_tree.nodes)
    assert [n.text for n in baseline_tree.nodes] == [n.text for n in llm_tree.nodes]


def test_t3_compare_accepts_identical_parses(tool_context: ToolContext) -> None:
    """T3 compare_candidates should score identical trees at ≥ 0.8."""
    product = _product("INGREDIENTS: WATER, SALT.")
    baseline_result = t2_run(T2Input(product_context=product), tool_context)
    llm_result = llm_run(product, tool_context)

    baseline_tree = IngredientTree.model_validate(baseline_result.output)
    llm_tree = IngredientTree.model_validate(llm_result.output)

    compare_result = t3_run(
        T3Input(
            tree=baseline_tree,
            mode="compare_candidates",
            candidate_trees=[llm_tree],
        ),
        tool_context,
    )
    assert compare_result.is_ok
    assert compare_result.output["best_score"] >= 0.8
    assert compare_result.output["recommendation"] == "accept_best_candidate"
    assert compare_result.output["selected"]


def test_t3_compare_detects_divergent_parse(tool_context: ToolContext) -> None:
    """T3 should route to expert review when trees differ substantially."""
    # Baseline parses a 3-ingredient label.
    reference_result = t2_run(
        T2Input(product_context=_product("INGREDIENTS: WATER, SALT, YEAST.")),
        tool_context,
    )
    reference = IngredientTree.model_validate(reference_result.output)

    # Candidate parses a completely different label.
    candidate_result = t2_run(
        T2Input(
            product_context=_product("INGREDIENTS: SUGAR, CORN SYRUP, HIGH FRUCTOSE CORN SYRUP.")
        ),
        tool_context,
    )
    candidate = IngredientTree.model_validate(candidate_result.output)

    compare_result = t3_run(
        T3Input(
            tree=reference,
            mode="compare_candidates",
            candidate_trees=[candidate],
        ),
        tool_context,
    )
    assert not compare_result.output["valid"]
    assert compare_result.output["recommendation"] == "route_to_expert_review"
    assert compare_result.output["unresolved"]


def test_dual_parser_handles_nested_parentheses(tool_context: ToolContext) -> None:
    """Both parsers should handle parenthesized sub-ingredients identically."""
    product = _product(
        "INGREDIENTS: ENRICHED FLOUR (WHEAT FLOUR, NIACIN, REDUCED IRON), "
        "VEGETABLE OIL (CANOLA OIL, SUNFLOWER OIL)."
    )
    baseline_result = t2_run(T2Input(product_context=product), tool_context)
    llm_result = llm_run(product, tool_context)

    baseline_tree = IngredientTree.model_validate(baseline_result.output)
    llm_tree = IngredientTree.model_validate(llm_result.output)

    assert len(baseline_tree.nodes) == len(llm_tree.nodes)
    # Verify parent-child structure is identical.
    for bn, ln in zip(baseline_tree.nodes, llm_tree.nodes, strict=False):
        assert bn.text == ln.text
        assert bn.parent_id == ln.parent_id
        assert bn.children_ids == ln.children_ids


def test_dual_parser_handles_two_percent_group(tool_context: ToolContext) -> None:
    """Both parsers should handle CONTAINS 2% OR LESS OF identically."""
    product = _product("INGREDIENTS: OATS, WATER. CONTAINS 2% OR LESS OF: SALT, CALCIUM CARBONATE.")
    baseline_result = t2_run(T2Input(product_context=product), tool_context)
    llm_result = llm_run(product, tool_context)

    baseline_tree = IngredientTree.model_validate(baseline_result.output)
    llm_tree = IngredientTree.model_validate(llm_result.output)

    assert len(baseline_tree.groups) == len(llm_tree.groups) == 1
    bg = baseline_tree.groups[0]
    lg = llm_tree.groups[0]
    assert bg.kind == lg.kind == "two_percent_or_less"
    assert len(bg.node_ids) == len(lg.node_ids)
