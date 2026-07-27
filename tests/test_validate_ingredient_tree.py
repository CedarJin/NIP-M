"""T3 validate_ingredient_tree regression tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from nip_m.models.ingredient_tree import (
    CharSpan,
    DeclaredPercentage,
    IngredientGroup,
    IngredientNode,
    IngredientTree,
)
from nip_m.models.shared import Interval, RelationEnum, ToolContext
from nip_m.tools.parse_ingredient_label.baseline import parse_text
from nip_m.tools.validate_ingredient_tree.contract import Input, run

BAD_TREES_DIR = Path(__file__).resolve().parent.parent / "examples" / "bad_trees"


def _node(
    node_id: str,
    text: str,
    start: int,
    end: int,
    *,
    parent_id: str | None = None,
    children_ids: list[str] | None = None,
    percentage: DeclaredPercentage | None = None,
    group_id: str | None = None,
) -> IngredientNode:
    return IngredientNode(
        node_id=node_id,
        text=text,
        span=CharSpan(start=start, end=end),
        parent_id=parent_id,
        children_ids=children_ids or [],
        group_id=group_id,
        percentage=percentage,
    )


def _tree(
    raw_text: str, nodes: list[IngredientNode], groups: list[IngredientGroup] | None = None
) -> IngredientTree:
    return IngredientTree(raw_text=raw_text, nodes=nodes, groups=groups or [])


def _bad_trees() -> list[tuple[str, IngredientTree]]:
    raw = "INGREDIENTS: A, B."
    return [
        (
            "span_overlap",
            _tree(
                raw,
                [
                    _node("ing_001", "A", 13, 15),
                    _node("ing_002", "B", 14, 16),
                ],
            ),
        ),
        (
            "missing_parent",
            _tree(raw, [_node("ing_001", "A", 13, 14, parent_id="ing_999")]),
        ),
        (
            "percentage_upper_gt_one",
            _tree(
                raw,
                [
                    _node(
                        "ing_001",
                        "A",
                        13,
                        14,
                        percentage=DeclaredPercentage(
                            interval=Interval(upper=1.5, relation=RelationEnum.LE)
                        ),
                    )
                ],
            ),
        ),
        (
            "percentage_lower_lt_zero",
            _tree(
                raw,
                [
                    _node(
                        "ing_001",
                        "A",
                        13,
                        14,
                        percentage=DeclaredPercentage(
                            interval=Interval(lower=-0.1, relation=RelationEnum.GE)
                        ),
                    )
                ],
            ),
        ),
        (
            "group_missing_node",
            _tree(
                raw,
                [_node("ing_001", "A", 13, 14)],
                [
                    IngredientGroup(
                        group_id="grp_001",
                        kind="two_percent_or_less",
                        span=CharSpan(start=0, end=10),
                        node_ids=["ing_999"],
                    )
                ],
            ),
        ),
        (
            "self_parent_cycle",
            _tree(raw, [_node("ing_001", "A", 13, 14, parent_id="ing_001")]),
        ),
        (
            "two_node_cycle",
            _tree(
                raw,
                [
                    _node("ing_001", "A", 13, 14, parent_id="ing_002", children_ids=["ing_002"]),
                    _node("ing_002", "B", 16, 17, parent_id="ing_001", children_ids=["ing_001"]),
                ],
            ),
        ),
        (
            "three_node_cycle",
            _tree(
                raw,
                [
                    _node("ing_001", "A", 13, 14, parent_id="ing_003", children_ids=["ing_002"]),
                    _node("ing_002", "B", 16, 17, parent_id="ing_001", children_ids=["ing_003"]),
                    _node("ing_003", "C", 19, 20, parent_id="ing_002", children_ids=["ing_001"]),
                ],
            ),
        ),
        (
            "duplicate_node_id",
            _tree(
                raw,
                [
                    _node("ing_001", "A", 13, 14),
                    _node("ing_001", "B", 16, 17),
                ],
            ),
        ),
        (
            "missing_child_reference",
            _tree(raw, [_node("ing_001", "A", 13, 14, children_ids=["ing_002"])]),
        ),
        (
            "child_parent_mismatch",
            _tree(
                raw,
                [
                    _node("ing_001", "A", 13, 14, children_ids=["ing_002"]),
                    _node("ing_002", "B", 16, 17, parent_id="ing_003"),
                ],
            ),
        ),
        (
            "parent_child_asymmetry",
            _tree(
                raw,
                [
                    _node("ing_001", "A", 13, 14),
                    _node("ing_002", "B", 16, 17, parent_id="ing_001"),
                ],
            ),
        ),
        (
            "empty_group_members",
            _tree(
                raw,
                [_node("ing_001", "A", 13, 14)],
                [
                    IngredientGroup(
                        group_id="grp_001",
                        kind="two_percent_or_less",
                        span=CharSpan(start=0, end=10),
                        node_ids=[],
                    )
                ],
            ),
        ),
        (
            "percentage_lower_gt_one",
            _tree(
                raw,
                [
                    _node(
                        "ing_001",
                        "A",
                        13,
                        14,
                        percentage=DeclaredPercentage(
                            interval=Interval(lower=1.2, relation=RelationEnum.GE)
                        ),
                    )
                ],
            ),
        ),
        (
            "percentage_upper_lt_zero",
            _tree(
                raw,
                [
                    _node(
                        "ing_001",
                        "A",
                        13,
                        14,
                        percentage=DeclaredPercentage(
                            interval=Interval(upper=-0.01, relation=RelationEnum.LE)
                        ),
                    )
                ],
            ),
        ),
        (
            "nested_span_overlap",
            _tree(
                raw,
                [
                    _node("ing_001", "A (B)", 13, 18),
                    _node("ing_002", "B", 16, 17, parent_id="ing_001"),
                ],
            ),
        ),
        (
            "group_two_missing_nodes",
            _tree(
                raw,
                [_node("ing_001", "A", 13, 14)],
                [
                    IngredientGroup(
                        group_id="grp_001",
                        kind="vitamins_and_minerals",
                        span=CharSpan(start=0, end=10),
                        node_ids=["ing_002", "ing_003"],
                    )
                ],
            ),
        ),
        (
            "broken_parent_and_overlap",
            _tree(
                raw,
                [
                    _node("ing_001", "A", 13, 16, parent_id="ing_999"),
                    _node("ing_002", "B", 15, 17),
                ],
            ),
        ),
        (
            "child_points_to_missing_parent",
            _tree(
                raw,
                [
                    _node("ing_001", "A", 13, 14, children_ids=["ing_002"]),
                    _node("ing_002", "B", 16, 17, parent_id="ing_001", children_ids=["ing_003"]),
                ],
            ),
        ),
        (
            "multi_issue_tree",
            _tree(
                raw,
                [
                    _node("ing_001", "A", 13, 17, parent_id="ing_002", children_ids=["ing_002"]),
                    _node("ing_002", "B", 16, 18, parent_id="ing_001", children_ids=["ing_001"]),
                ],
            ),
        ),
    ]


@pytest.mark.parametrize(("label", "tree"), _bad_trees())
def test_bad_trees_are_rejected(
    label: str, tree: IngredientTree, tool_context: ToolContext
) -> None:
    result = run(Input(tree=tree), tool_context)
    assert result.status in {"partial", "error"}, label
    assert result.output["valid"] is False
    assert result.output["issues"]


def test_valid_reference_tree_passes(tool_context: ToolContext) -> None:
    tree = parse_text("INGREDIENTS: WATER, WHOLE WHEAT FLOUR, YEAST, SALT.")
    result = run(Input(tree=tree), tool_context)
    assert result.status == "success"
    assert result.output["valid"] is True


def test_compare_candidates_selects_matching_tree(tool_context: ToolContext) -> None:
    reference = parse_text("INGREDIENTS: WATER, SALT.")
    alternate = parse_text("INGREDIENTS: WATER, SALT.")
    mismatch = parse_text("INGREDIENTS: WATER, YEAST, SALT.")

    result = run(
        Input(
            tree=reference,
            mode="compare_candidates",
            candidate_trees=[alternate, mismatch],
        ),
        tool_context,
    )
    assert result.output["best_score"] >= 0.8
    assert result.output["selected"] == [n.node_id for n in alternate.nodes]
    assert result.output["recommendation"] == "accept_best_candidate"


def test_compare_candidates_routes_low_agreement(tool_context: ToolContext) -> None:
    reference = parse_text("INGREDIENTS: WATER, SALT.")
    mismatch = parse_text("INGREDIENTS: SUGAR, CORN SYRUP, HIGH FRUCTOSE CORN SYRUP.")

    result = run(
        Input(tree=reference, mode="compare_candidates", candidate_trees=[mismatch]),
        tool_context,
    )
    assert result.output["valid"] is False
    assert result.output["recommendation"] == "route_to_expert_review"
    assert result.output["unresolved"]


def _load_bad_trees() -> list[tuple[str, IngredientTree, str]]:
    """Load all bad-tree JSON files from examples/bad_trees/."""
    cases: list[tuple[str, IngredientTree, str]] = []
    for path in sorted(BAD_TREES_DIR.glob("bad_*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        expected = data.pop("expected_error_contains", "")
        data.pop("case_id", None)
        data.pop("description", None)
        tree = IngredientTree.model_validate(data)
        cases.append((path.name, tree, expected))
    return cases


@pytest.mark.parametrize(("filename", "tree", "expected_error"), _load_bad_trees())
def test_json_bad_trees_are_rejected(
    filename: str,
    tree: IngredientTree,
    expected_error: str,
    tool_context: ToolContext,
) -> None:
    result = run(Input(tree=tree), tool_context)
    assert result.status in {"partial", "error"}, (
        f"{filename}: expected rejection, got status={result.status}"
    )
    assert result.output["valid"] is False, f"{filename}: should be invalid"
    if expected_error:
        messages = [i.get("message", "") for i in result.output["issues"]]
        all_text = "; ".join(messages)
        assert expected_error.lower() in all_text.lower(), (
            f"{filename}: expected '{expected_error}' in issues, got: {all_text}"
        )
