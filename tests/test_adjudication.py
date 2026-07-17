"""Adjudication workflow tests."""

from __future__ import annotations

import pytest

from nip_m.evidence_store.adjudication import (
    adjudicate_review,
    complete_promotion_workflow,
    resolve_disagreement,
    submit_for_second_review,
)
from nip_m.evidence_store.store import get_evidence_store


def test_second_review_to_promotion() -> None:
    store = get_evidence_store()
    record = {
        "review_id": "rev_adj001",
        "trace_id": "trace-1",
        "decision": "accept",
        "rationale": "test",
        "evidence_scope": "semantic_mapping",
        "reviewer": "a@local",
        "adjudication_status": "pending",
        "reviewed_object": {},
        "recorded_at": "2026-07-17T00:00:00+00:00",
        "idempotency_key": "adj-key-1",
    }
    store.save_review(record)
    submit_for_second_review("rev_adj001", store=store)
    adjudicate_review("rev_adj001", "approved", adjudicator="lead@local", store=store)
    promotion = complete_promotion_workflow(
        "rev_adj001",
        lead_reviewer="lead@local",
        store=store,
    )
    assert promotion["target_asset"] == "canonical_concepts"
    review = store.get_review("rev_adj001")
    assert review is not None
    assert review["adjudication_status"] == "promoted"


def test_disagreement_resolution() -> None:
    store = get_evidence_store()
    record = {
        "review_id": "rev_adj002",
        "trace_id": "trace-2",
        "decision": "reject_proxy",
        "rationale": "test",
        "evidence_scope": "database_proxy",
        "reviewer": "a@local",
        "adjudication_status": "second_review",
        "reviewed_object": {},
        "recorded_at": "2026-07-17T00:00:00+00:00",
        "idempotency_key": "adj-key-2",
    }
    store.save_review(record)
    adjudicate_review("rev_adj002", "rejected", adjudicator="b@local", store=store)
    updated = resolve_disagreement(
        "rev_adj002",
        resolution="Lead selected alternate proxy.",
        adjudicator="lead@local",
        store=store,
    )
    assert updated["adjudication_status"] == "approved"


def test_cannot_promote_from_pending() -> None:
    store = get_evidence_store()
    record = {
        "review_id": "rev_adj003",
        "trace_id": "trace-3",
        "decision": "accept",
        "rationale": "test",
        "evidence_scope": "parser_correction",
        "reviewer": "a@local",
        "adjudication_status": "pending",
        "reviewed_object": {},
        "recorded_at": "2026-07-17T00:00:00+00:00",
        "idempotency_key": "adj-key-3",
    }
    store.save_review(record)
    with pytest.raises(ValueError, match="approved"):
        from nip_m.evidence_store.promotion import promote_review

        promote_review("rev_adj003", approved_by="lead@local", store=store)
