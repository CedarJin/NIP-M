"""T3 validate_ingredient_tree — baseline implementation."""

from __future__ import annotations

from typing import TYPE_CHECKING

from nip_m.models.ingredient_tree import IngredientTree
from nip_m.models.shared import ToolContext
from nip_m.models.tool_result import ToolError, ToolResult
from nip_m.tools.common import error_result, ok_result, partial_result

if TYPE_CHECKING:
    from nip_m.tools.validate_ingredient_tree.contract import Input


def _validate(tree: IngredientTree) -> tuple[bool, list[ToolError]]:
    issues: list[ToolError] = []
    node_ids = {n.node_id for n in tree.nodes}
    nodes_by_id = {n.node_id: n for n in tree.nodes}

    # Duplicate node IDs.
    if len(node_ids) != len(tree.nodes):
        issues.append(
            ToolError(
                code="TREE_VALIDATION_FAILED",
                message="Duplicate node_id values detected.",
            )
        )

    # Span overlap check.
    for i, a in enumerate(tree.nodes):
        for b in tree.nodes[i + 1 :]:
            if a.span.start < b.span.end and b.span.start < a.span.end:
                issues.append(
                    ToolError(
                        code="TREE_VALIDATION_FAILED",
                        message=f"Span overlap: {a.node_id} and {b.node_id}",
                        detail={"a": a.span.model_dump(), "b": b.span.model_dump()},
                    )
                )

    # Parent references exist and child links are symmetric.
    for node in tree.nodes:
        if node.parent_id is not None and node.parent_id not in node_ids:
            issues.append(
                ToolError(
                    code="TREE_VALIDATION_FAILED",
                    message=f"Missing parent {node.parent_id} for {node.node_id}",
                )
            )
        if node.parent_id == node.node_id:
            issues.append(
                ToolError(
                    code="TREE_VALIDATION_FAILED",
                    message=f"Self-parent cycle for {node.node_id}",
                )
            )
        parent = nodes_by_id.get(node.parent_id) if node.parent_id else None
        if parent is not None and node.node_id not in parent.children_ids:
            issues.append(
                ToolError(
                    code="TREE_VALIDATION_FAILED",
                    message=f"Parent/child mismatch: {parent.node_id} -> {node.node_id}",
                )
            )
        for child_id in node.children_ids:
            if child_id not in node_ids:
                issues.append(
                    ToolError(
                        code="TREE_VALIDATION_FAILED",
                        message=f"Missing child {child_id} for {node.node_id}",
                    )
                )
            elif nodes_by_id[child_id].parent_id != node.node_id:
                issues.append(
                    ToolError(
                        code="TREE_VALIDATION_FAILED",
                        message=f"Child parent mismatch: {child_id} under {node.node_id}",
                    )
                )

    # Cycle detection over parent pointers.
    for node in tree.nodes:
        seen: set[str] = set()
        current: str | None = node.node_id
        while current is not None:
            if current in seen:
                issues.append(
                    ToolError(
                        code="TREE_VALIDATION_FAILED",
                        message=f"Cycle detected involving {current}",
                    )
                )
                break
            seen.add(current)
            current = nodes_by_id[current].parent_id if current in nodes_by_id else None

    # Percentage validity.
    for node in tree.nodes:
        if node.percentage is not None:
            interval = node.percentage.interval
            if interval.lower is not None and (interval.lower < 0 or interval.lower > 1):
                issues.append(
                    ToolError(
                        code="TREE_VALIDATION_FAILED",
                        message=f"Percentage out of [0,1] for {node.node_id}",
                    )
                )
            if interval.upper is not None and (interval.upper < 0 or interval.upper > 1):
                issues.append(
                    ToolError(
                        code="TREE_VALIDATION_FAILED",
                        message=f"Percentage out of [0,1] for {node.node_id}",
                    )
                )

    # Group integrity.
    for group in tree.groups:
        if not group.node_ids:
            issues.append(
                ToolError(
                    code="TREE_VALIDATION_FAILED",
                    message=f"Group {group.group_id} has no member nodes.",
                )
            )
        for node_id in group.node_ids:
            if node_id not in node_ids:
                issues.append(
                    ToolError(
                        code="TREE_VALIDATION_FAILED",
                        message=f"Group {group.group_id} references missing node {node_id}",
                    )
                )

    valid = len(issues) == 0
    return valid, issues


def _span_key(tree: IngredientTree, node_id: str) -> tuple[int, int, str]:
    node = next(n for n in tree.nodes if n.node_id == node_id)
    return (node.span.start, node.span.end, node.text)


def _edge_set(tree: IngredientTree) -> set[tuple[str, str]]:
    edges: set[tuple[str, str]] = set()
    for node in tree.nodes:
        for child_id in node.children_ids:
            edges.add((node.node_id, child_id))
    return edges


def _group_signature(tree: IngredientTree) -> set[tuple[str, tuple[str, ...]]]:
    return {(group.kind, tuple(sorted(group.node_ids))) for group in tree.groups}


def _compare_trees(reference: IngredientTree, candidate: IngredientTree) -> dict:
    ref_ids = {n.node_id for n in reference.nodes}
    cand_ids = {n.node_id for n in candidate.nodes}
    shared_ids = sorted(ref_ids & cand_ids)

    span_matches = 0
    for node_id in shared_ids:
        if _span_key(reference, node_id) == _span_key(candidate, node_id):
            span_matches += 1
    span_rate = span_matches / len(shared_ids) if shared_ids else 0.0

    ref_edges = _edge_set(reference)
    cand_edges = _edge_set(candidate)
    edge_union = ref_edges | cand_edges
    edge_rate = len(ref_edges & cand_edges) / len(edge_union) if edge_union else 1.0

    ref_groups = _group_signature(reference)
    cand_groups = _group_signature(candidate)
    group_union = ref_groups | cand_groups
    group_rate = len(ref_groups & cand_groups) / len(group_union) if group_union else 1.0

    node_alignment = len(shared_ids) / max(len(ref_ids | cand_ids), 1)
    score = 0.4 * span_rate + 0.3 * edge_rate + 0.2 * group_rate + 0.1 * node_alignment

    unresolved = sorted(
        (ref_ids ^ cand_ids)
        | {nid for nid in shared_ids if _span_key(reference, nid) != _span_key(candidate, nid)}
    )

    return {
        "candidate_node_ids": [n.node_id for n in candidate.nodes],
        "span_agreement_rate": span_rate,
        "edge_agreement_rate": edge_rate,
        "group_agreement_rate": group_rate,
        "node_alignment_rate": node_alignment,
        "score": score,
        "unresolved": unresolved,
    }


def _compare_candidates(reference: IngredientTree, candidates: list[IngredientTree]) -> dict:
    comparisons = []
    best_score = -1.0
    best_ids: list[str] = []
    unresolved: list[str] = []

    for idx, candidate in enumerate(candidates):
        metrics = _compare_trees(reference, candidate)
        metrics["candidate_index"] = idx
        comparisons.append(metrics)
        if metrics["score"] > best_score:
            best_score = metrics["score"]
            best_ids = metrics["candidate_node_ids"]
            unresolved = metrics["unresolved"]

    recommendation = "accept_best_candidate" if best_score >= 0.8 else "route_to_expert_review"
    return {
        "valid": best_score >= 0.8,
        "issues": [],
        "selected": best_ids,
        "unresolved": unresolved,
        "recommendation": recommendation,
        "comparisons": comparisons,
        "best_score": best_score,
    }


def run(input: Input, ctx: ToolContext) -> ToolResult:
    try:
        if input.mode == "compare_candidates":
            candidates = input.candidate_trees or [input.tree]
            output = _compare_candidates(input.tree, candidates)
            if output["valid"]:
                return ok_result(
                    "validate_ingredient_tree",
                    input.model_dump(),
                    ctx,
                    output,
                )
            return partial_result(
                "validate_ingredient_tree",
                input.model_dump(),
                ctx,
                output,
                [],
            )

        valid, issues = _validate(input.tree)
        output = {
            "valid": valid,
            "issues": [i.model_dump() for i in issues],
            "selected": [n.node_id for n in input.tree.nodes] if valid else [],
            "unresolved": [i.message for i in issues] if not valid else [],
            "recommendation": None if valid else "reject_tree",
        }
        if valid:
            return ok_result("validate_ingredient_tree", input.model_dump(), ctx, output)
        return partial_result(
            "validate_ingredient_tree",
            input.model_dump(),
            ctx,
            output,
            issues,
        )
    except Exception as exc:  # noqa: BLE001
        return error_result(
            "validate_ingredient_tree",
            input.model_dump(),
            ctx,
            code="TREE_VALIDATION_FAILED",
            message=str(exc),
        )
