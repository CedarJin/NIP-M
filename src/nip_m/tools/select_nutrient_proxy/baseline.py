"""T8 select_nutrient_proxy — baseline implementation."""

from __future__ import annotations

from typing import TYPE_CHECKING

from nip_m.evaluation.baselines import score_components
from nip_m.models.food_candidate_set import FoodCandidate
from nip_m.models.shared import ToolContext
from nip_m.models.tool_result import ToolResult
from nip_m.policies_loader import effective_mapping_weights
from nip_m.tools.common import abstain_result, ok_result

if TYPE_CHECKING:
    from nip_m.tools.select_nutrient_proxy.contract import Input


def _score_candidate(
    candidate: FoodCandidate, weights: dict[str, float], profile: str
) -> tuple[float, str]:
    scores = candidate.scores
    taxonomy_label = str(scores.get("taxonomy", "exact"))
    compat_map = effective_mapping_weights().get("taxonomy_compatibility", {})
    taxonomy = float(compat_map.get("exact" if taxonomy_label == "exact" else taxonomy_label, 0.0))
    if taxonomy_label == "exact":
        taxonomy = float(compat_map.get("exact", 1.0))
    elif taxonomy_label in compat_map:
        taxonomy = float(compat_map[taxonomy_label])
    else:
        taxonomy = float(compat_map.get("compatible", 0.7))

    total, _components = score_components(
        profile=profile,
        name=float(scores.get("name", 0.0)),
        taxonomy=taxonomy,
        state=float(scores.get("state", 1.0)),
        nutrient_prior=float(scores.get("nutrient_prior", 0.0)),
        record_quality=1.0 if candidate.snapshot_hash else 0.0,
        weights=weights,
    )
    compat = "incompatible" if taxonomy <= 0.0 else ("exact" if taxonomy >= 1.0 else "compatible")
    return total, compat


def run(input: Input, ctx: ToolContext) -> ToolResult:
    policy = effective_mapping_weights()
    weights = input.weights or policy.get("weights", {})
    threshold = float(policy.get("abstain_threshold", 0.45))
    profile = "B2"
    cs = input.candidate_set
    if not cs.candidates:
        return abstain_result(
            "select_nutrient_proxy",
            input.model_dump(),
            ctx,
            code="PROXY_SELECTION_ABSTAIN",
            message="No candidates available.",
            recommended_next_tool="record_expert_review",
        )

    ranked: list[tuple[float, str, FoodCandidate]] = []
    for candidate in cs.candidates:
        score, compat = _score_candidate(candidate, weights, profile)
        if compat == "incompatible":
            continue
        ranked.append((score, compat, candidate))

    if not ranked:
        return abstain_result(
            "select_nutrient_proxy",
            input.model_dump(),
            ctx,
            code="PROXY_SELECTION_ABSTAIN",
            message="All candidates taxonomy incompatible.",
            recommended_next_tool="record_expert_review",
        )

    ranked.sort(key=lambda item: item[0], reverse=True)
    best_score, _compat, best = ranked[0]
    if best_score < threshold:
        return abstain_result(
            "select_nutrient_proxy",
            input.model_dump(),
            ctx,
            code="PROXY_SELECTION_ABSTAIN",
            message=f"Top score {best_score:.4f} below abstain threshold.",
            recommended_next_tool="record_expert_review",
        )

    output = {
        "node_id": cs.node_id,
        "selected_candidate_id": best.candidate_id,
        "score": best_score,
        "abstain": False,
        "reason": f"Selected {best.candidate_id} with score {best_score:.4f}",
        "ranked_candidate_ids": [item[2].candidate_id for item in ranked[:3]],
    }
    return ok_result("select_nutrient_proxy", input.model_dump(), ctx, output)
