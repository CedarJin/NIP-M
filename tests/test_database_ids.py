"""Bridge seed and T6 database validation tests."""

from __future__ import annotations

import pytest

from nip_m.adapters.databases.fdc import get_fdc_adapter
from nip_m.evidence_store.loader import load_bridge_seed
from nip_m.models.food_candidate_set import FoodCandidate, FoodCandidateSet
from nip_m.models.shared import ToolContext
from nip_m.tools.validate_food_record.contract import Input, run


def test_bridge_seed_has_two_hundred_entries() -> None:
    seed = load_bridge_seed()
    assert seed["bridge_count"] == 200
    assert len(seed["bridges"]) == 200


@pytest.mark.parametrize(
    "concept_id",
    sorted(load_bridge_seed()["bridges"].keys()),
)
def test_bridge_entry_passes_t6(concept_id: str, tool_context: ToolContext) -> None:
    bridge = load_bridge_seed()["bridges"][concept_id]
    cs = FoodCandidateSet(
        node_id="ing_000",
        candidates=[
            FoodCandidate(
                candidate_id=f"cand_{concept_id}",
                database="fdc",
                record_id=bridge["record_id"],
                description=bridge["description"],
                data_type=bridge["data_type"],
                snapshot_hash=bridge["snapshot_hash"],
                release=bridge["release"],
                source_tier=bridge.get("source_tier", 1),
            )
        ],
    )
    result = run(Input(candidate_set=cs), tool_context)
    assert result.status == "success", concept_id
    assert len(result.output["candidates"]) == 1


def test_missing_snapshot_hash_fails_without_adapter_match(tool_context: ToolContext) -> None:
    cs = FoodCandidateSet(
        node_id="ing_000",
        candidates=[
            FoodCandidate(
                candidate_id="cand_bad",
                database="fdc",
                record_id="999999999",
                description="missing",
                data_type="Foundation",
                snapshot_hash=None,
            )
        ],
    )
    result = run(Input(candidate_set=cs), tool_context)
    assert result.status == "partial"
    assert len(result.output["candidates"]) == 0


def test_invalid_data_type_rejected(tool_context: ToolContext) -> None:
    bridge = next(iter(load_bridge_seed()["bridges"].values()))
    cs = FoodCandidateSet(
        node_id="ing_000",
        candidates=[
            FoodCandidate(
                candidate_id="cand_bad",
                database="fdc",
                record_id=bridge["record_id"],
                description=bridge["description"],
                data_type="Branded",
                snapshot_hash=bridge["snapshot_hash"],
                release=bridge["release"],
            )
        ],
    )
    result = run(Input(candidate_set=cs), tool_context)
    assert result.status == "partial"
    assert len(result.output["candidates"]) == 0


def test_adapter_rejects_unknown_record() -> None:
    adapter = get_fdc_adapter()
    result = adapter.validate_record("999999999")
    assert result["valid"] is False
