"""T10 evaluate_mapping_with_solver — baseline implementation."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from nip_m.adapters.solvers.nusol_t.adapter import (
    evaluate as run_solver,
)
from nip_m.adapters.solvers.nusol_t.adapter import (
    solver_feasible,
    tolerance_budget_usage,
)
from nip_m.models.food_candidate_set import FoodCandidate
from nip_m.models.mapped_ingredient_graph import MappedIngredientGraph, SelectedCandidate
from nip_m.models.shared import ToolContext
from nip_m.models.tool_result import ToolResult
from nip_m.policies_loader import load_solver_feedback
from nip_m.tools.common import abstain_result, ok_result

if TYPE_CHECKING:
    from nip_m.tools.evaluate_mapping_with_solver.contract import Input


def detect_oscillation(history: list[dict[str, str]], window: int = 3) -> bool:
    if len(history) < window:
        return False
    a, b, c = history[-3:]
    return a == c and a != b


def _assignment_key(assignment: dict[str, str]) -> dict[str, str]:
    return dict(sorted(assignment.items()))


def _current_assignment(graph: MappedIngredientGraph) -> dict[str, str]:
    return {sel.node_id: sel.candidate_id for sel in graph.selections if sel.candidate_id}


def _apply_assignment(
    graph: MappedIngredientGraph,
    assignment: dict[str, str],
) -> MappedIngredientGraph:
    selection_by_node = {sel.node_id: sel for sel in graph.selections}
    alternatives = graph.candidate_alternatives
    new_selections: list[SelectedCandidate] = []
    for node_id, candidate_id in assignment.items():
        current = selection_by_node.get(node_id)
        candidate: FoodCandidate | None = None
        if current and current.candidate and current.candidate.candidate_id == candidate_id:
            candidate = current.candidate
        else:
            for alt in alternatives.get(node_id, []):
                if alt.candidate_id == candidate_id:
                    candidate = alt
                    break
            if candidate is None and current and current.candidate:
                candidate = current.candidate
        new_selections.append(
            SelectedCandidate(
                node_id=node_id,
                candidate_id=candidate_id,
                candidate=candidate,
                selection_reason="lazy_expansion",
            )
        )
    return graph.model_copy(update={"selections": new_selections})


def _rank_implicated_nodes(result: dict[str, Any], graph: MappedIngredientGraph) -> list[str]:
    diagnostics = result.get("observation_diagnostics") or []
    if diagnostics:
        worst = max(
            diagnostics,
            key=lambda item: float(item.get("raw_violation", 0.0) or 0.0),
        )
        if float(worst.get("raw_violation", 0.0) or 0.0) <= 0.0:
            return []
    fractions = result.get("node_fractions") or {}
    if not fractions:
        return [sel.node_id for sel in graph.selections if sel.candidate_id][:1]
    return sorted(fractions, key=lambda node_id: fractions[node_id], reverse=True)


def _next_candidate_id(node_id: str, current_id: str, graph: MappedIngredientGraph) -> str | None:
    options = [sel.candidate_id for sel in graph.selections if sel.node_id == node_id]
    options.extend(alt.candidate_id for alt in graph.candidate_alternatives.get(node_id, []))
    seen = set()
    ordered: list[str] = []
    for candidate_id in options:
        if candidate_id not in seen:
            seen.add(candidate_id)
            ordered.append(candidate_id)
    if current_id not in ordered:
        return ordered[0] if ordered else None
    idx = ordered.index(current_id)
    if idx + 1 >= len(ordered):
        return None
    return ordered[idx + 1]


def evaluate(
    graph: MappedIngredientGraph,
    *,
    max_iterations: int,
    max_combinations: int,
    max_nodes_remapped_per_iteration: int,
) -> dict[str, Any]:
    policy = load_solver_feedback()
    history: list[dict[str, str]] = []
    assignment = _current_assignment(graph)
    if not assignment:
        return {
            "status": "abstain",
            "point_solution": None,
            "bounds_solution": None,
            "tolerance_budget_usage": 0.0,
            "implicated_nodes": [],
            "mapping_feedback": {"implicated_nodes": [], "candidate_penalties": {}},
            "combinations_tested": 0,
        }

    combinations_tested = 0
    best_result: dict[str, Any] | None = None
    best_assignment = dict(assignment)
    high_slack_threshold = float(
        policy.get("tolerance_budget", {}).get("high_slack_threshold", 0.60)
    )

    for _ in range(max_iterations):
        trial_graph = _apply_assignment(graph, assignment)
        solver_result = run_solver(trial_graph)
        combinations_tested += 1
        history.append(_assignment_key(assignment))
        usage = tolerance_budget_usage(solver_result)

        if detect_oscillation(
            history, window=int(policy.get("budget", {}).get("history_window", 3))
        ):
            return {
                "status": "oscillation",
                "point_solution": solver_result.get("node_fractions"),
                "bounds_solution": solver_result.get("bounds"),
                "tolerance_budget_usage": usage,
                "implicated_nodes": list(assignment),
                "mapping_feedback": {
                    "implicated_nodes": list(assignment),
                    "candidate_penalties": {},
                },
                "combinations_tested": combinations_tested,
            }

        if solver_feasible(solver_result) and usage <= high_slack_threshold:
            return {
                "status": "feasible",
                "point_solution": solver_result.get("node_fractions"),
                "bounds_solution": solver_result.get("bounds"),
                "tolerance_budget_usage": usage,
                "implicated_nodes": [],
                "mapping_feedback": {"implicated_nodes": [], "candidate_penalties": {}},
                "combinations_tested": combinations_tested,
            }

        if best_result is None or usage < tolerance_budget_usage(best_result):
            best_result = solver_result
            best_assignment = dict(assignment)

        implicated = _rank_implicated_nodes(solver_result, trial_graph)[
            :max_nodes_remapped_per_iteration
        ]
        expanded = False
        for node_id in implicated:
            if combinations_tested >= max_combinations:
                break
            nxt = _next_candidate_id(node_id, assignment[node_id], graph)
            if nxt is None or nxt == assignment[node_id]:
                continue
            assignment[node_id] = nxt
            expanded = True
            break
        if not expanded:
            break

    if best_result is not None and solver_feasible(best_result):
        return {
            "status": "feasible",
            "point_solution": best_result.get("node_fractions"),
            "bounds_solution": best_result.get("bounds"),
            "tolerance_budget_usage": tolerance_budget_usage(best_result),
            "implicated_nodes": [],
            "mapping_feedback": {"implicated_nodes": [], "candidate_penalties": {}},
            "combinations_tested": combinations_tested,
        }

    return {
        "status": "abstain",
        "point_solution": None,
        "bounds_solution": None,
        "tolerance_budget_usage": tolerance_budget_usage(best_result or {}),
        "implicated_nodes": list(best_assignment),
        "mapping_feedback": {
            "implicated_nodes": list(best_assignment),
            "candidate_penalties": {},
        },
        "combinations_tested": combinations_tested,
    }


def run(input: Input, ctx: ToolContext) -> ToolResult:
    policy = load_solver_feedback().get("budget", {})
    result = evaluate(
        input.graph,
        max_iterations=input.max_iterations or int(policy.get("max_iterations", 3)),
        max_combinations=input.max_combinations or int(policy.get("max_combinations", 100)),
        max_nodes_remapped_per_iteration=input.max_nodes_remapped_per_iteration
        or int(policy.get("max_nodes_remapped_per_iteration", 2)),
    )
    if result["status"] == "oscillation":
        return abstain_result(
            "evaluate_mapping_with_solver",
            input.model_dump(),
            ctx,
            code="MAPPING_OSCILLATION_DETECTED",
            message="Solver mapping oscillation detected (A→B→A).",
            recommended_next_tool="record_expert_review",
            detail={"implicated_nodes": result["implicated_nodes"]},
        )
    if result["status"] == "abstain":
        return abstain_result(
            "evaluate_mapping_with_solver",
            input.model_dump(),
            ctx,
            code="SOLVER_BUDGET_EXHAUSTED",
            message="Solver search exhausted budget without feasible mapping.",
            recommended_next_tool="record_expert_review",
            detail={"combinations_tested": result["combinations_tested"]},
        )
    return ok_result(
        "evaluate_mapping_with_solver",
        input.model_dump(),
        ctx,
        {
            "status": result["status"],
            "point_solution": result["point_solution"],
            "bounds_solution": result["bounds_solution"],
            "tolerance_budget_usage": result["tolerance_budget_usage"],
            "implicated_nodes": result["implicated_nodes"],
            "mapping_feedback": result["mapping_feedback"],
            "combinations_tested": result["combinations_tested"],
        },
    )
