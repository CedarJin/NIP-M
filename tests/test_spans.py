"""Span regression tests for reference cases."""

from __future__ import annotations

from typing import Any

import pytest

from nip_m.tools.parse_ingredient_label.baseline import parse_text
from tests.conftest import load_reference_cases


def _nodes_texts(nodes: list[Any]) -> list[str]:
    return [n.text for n in nodes]


@pytest.mark.parametrize("case", load_reference_cases(), ids=lambda c: c["case_id"])
def test_reference_case_node_count(case: dict[str, Any]) -> None:
    tree = parse_text(case["raw_text"])
    expected = case["expected_features"]
    if "node_count" in expected:
        assert len(tree.nodes) == expected["node_count"]


@pytest.mark.parametrize("case", load_reference_cases(), ids=lambda c: c["case_id"])
def test_reference_case_node_texts(case: dict[str, Any]) -> None:
    tree = parse_text(case["raw_text"])
    expected = case["expected_features"]
    if "node_texts" in expected:
        assert _nodes_texts(tree.nodes) == expected["node_texts"]


@pytest.mark.parametrize("case", load_reference_cases(), ids=lambda c: c["case_id"])
def test_reference_case_spans_are_half_open(case: dict[str, Any]) -> None:
    tree = parse_text(case["raw_text"])
    for node in tree.nodes:
        assert node.span.start < node.span.end
        # Text slice matches node text (allowing strip).
        assert tree.raw_text[node.span.start : node.span.end].strip() == node.text


@pytest.mark.parametrize("case", load_reference_cases(), ids=lambda c: c["case_id"])
def test_reference_case_groups(case: dict[str, Any]) -> None:
    tree = parse_text(case["raw_text"])
    expected = case["expected_features"]
    if "group_count" in expected:
        assert len(tree.groups) == expected["group_count"]
    if "group_kinds" in expected:
        assert [g.kind for g in tree.groups] == expected["group_kinds"]


@pytest.mark.parametrize("case", load_reference_cases(), ids=lambda c: c["case_id"])
def test_reference_case_organic_markers(case: dict[str, Any]) -> None:
    tree = parse_text(case["raw_text"])
    expected = case["expected_features"]
    if "organic_node_count" in expected:
        organic = [n for n in tree.nodes if "organic" in n.markers]
        assert len(organic) == expected["organic_node_count"]
        assert [n.text for n in organic] == expected["organic_node_texts"]


@pytest.mark.parametrize("case", load_reference_cases(), ids=lambda c: c["case_id"])
def test_reference_case_explicit_percentages(case: dict[str, Any]) -> None:
    tree = parse_text(case["raw_text"])
    expected = case["expected_features"]
    if "nodes_with_percentage" in expected:
        texts = [n.text for n in tree.nodes if n.percentage is not None]
        assert texts == expected["nodes_with_percentage"]


@pytest.mark.parametrize("case", load_reference_cases(), ids=lambda c: c["case_id"])
def test_reference_case_parent_child_edges(case: dict[str, Any]) -> None:
    tree = parse_text(case["raw_text"])
    expected = case["expected_features"]
    if "parent_child_edges" not in expected:
        return
    for edge in expected["parent_child_edges"]:
        parent = next(n for n in tree.nodes if n.text == edge["parent"])
        child_texts = [c.text for c in tree.nodes if c.node_id in parent.children_ids]
        assert child_texts == edge["children"]


@pytest.mark.parametrize("case", load_reference_cases(), ids=lambda c: c["case_id"])
def test_reference_case_unresolved_items(case: dict[str, Any]) -> None:
    tree = parse_text(case["raw_text"])
    expected = case["expected_features"]
    if "unresolved_items" in expected:
        assert tree.unresolved_items == expected["unresolved_items"]
