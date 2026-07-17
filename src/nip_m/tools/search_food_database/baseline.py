"""T5 search_food_database — baseline implementation."""

from __future__ import annotations

from typing import TYPE_CHECKING

from nip_m.adapters.databases.fdc import get_fdc_adapter
from nip_m.evidence_store.loader import bridge_entry, synonym_entries
from nip_m.models.food_candidate_set import FoodCandidate, FoodCandidateSet
from nip_m.models.shared import ToolContext
from nip_m.models.tool_result import ToolResult
from nip_m.policies_loader import load_candidate_source_policy
from nip_m.tools.common import abstain_result, ok_result

if TYPE_CHECKING:
    from nip_m.tools.search_food_database.contract import Input


def _candidate_from_record(
    record: dict,
    *,
    candidate_id: str,
    name_score: float,
    source_tier: int = 1,
) -> FoodCandidate:
    return FoodCandidate(
        candidate_id=candidate_id,
        database="fdc",
        record_id=str(record["fdc_id"]),
        description=record["description"],
        data_type=record.get("data_type"),
        snapshot_hash=record.get("record_snapshot_hash"),
        release=record.get("release"),
        source_tier=source_tier,
        scores={"name": name_score, "taxonomy": 1.0 if name_score >= 0.9 else 0.7},
    )


def _search_intent(input: Input) -> list[FoodCandidate]:
    adapter = get_fdc_adapter()
    policy = load_candidate_source_policy()
    allowed_types = policy.get("default_allowed_data_types", ["Foundation", "SR Legacy"])
    concept = input.intent.canonical_concept
    if concept is None:
        return []

    seen: set[str] = set()
    candidates: list[FoodCandidate] = []

    bridge = bridge_entry(concept)
    if bridge is not None:
        record = adapter.get_record(bridge["record_id"], bridge.get("release"))
        if record is not None:
            cand = _candidate_from_record(
                record,
                candidate_id=f"cand_bridge_{concept}",
                name_score=1.0,
                source_tier=bridge.get("source_tier", 1),
            )
            candidates.append(cand)
            seen.add(cand.record_id)

    query_parts = [concept.replace("_", " ")]
    query_parts.extend(input.intent.lexical_variants)
    for synonym in synonym_entries(concept):
        query_parts.append(synonym["phrase"])
    query = " ".join(dict.fromkeys(query_parts))

    for idx, record in enumerate(
        adapter.search(query, filters={"data_types": allowed_types}, top_k=input.top_k)
    ):
        record_id = str(record["fdc_id"])
        if record_id in seen:
            continue
        seen.add(record_id)
        candidates.append(
            _candidate_from_record(
                record,
                candidate_id=f"cand_{idx:03d}",
                name_score=float(record.get("score", 0.0)),
            )
        )

    return candidates[: input.top_k]


def run(input: Input, ctx: ToolContext) -> ToolResult:
    candidates = _search_intent(input)
    if not candidates:
        return abstain_result(
            "search_food_database",
            input.model_dump(),
            ctx,
            code="SEARCH_NO_CANDIDATES",
            message="No candidates found for intent.",
            recommended_next_tool="record_expert_review",
        )

    result = FoodCandidateSet(
        node_id=input.intent.node_id,
        intent_id=input.intent.node_id,
        candidates=candidates,
        provenance=ctx.provenance,
    )
    return ok_result("search_food_database", input.model_dump(), ctx, result.model_dump())
