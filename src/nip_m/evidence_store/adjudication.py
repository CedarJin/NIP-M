"""Expert review adjudication workflow."""

from __future__ import annotations

from typing import Any, Literal

from nip_m.evidence_store.constants import ADJUDICATION_STATUSES
from nip_m.evidence_store.store import EvidenceStore, get_evidence_store

AdjudicationDecision = Literal["approved", "rejected", "second_review"]


def _require_review(store: EvidenceStore, review_id: str) -> dict[str, Any]:
    review = store.get_review(review_id)
    if review is None:
        raise KeyError(f"Review not found: {review_id}")
    return review


def submit_for_second_review(
    review_id: str,
    *,
    store: EvidenceStore | None = None,
) -> dict[str, Any]:
    """Move a pending primary review into second review."""
    store = store or get_evidence_store()
    review = _require_review(store, review_id)
    if review["adjudication_status"] != "pending":
        raise ValueError("Only pending reviews can enter second review.")
    return store.update_adjudication(review_id, "second_review")


def adjudicate_review(
    review_id: str,
    decision: AdjudicationDecision,
    *,
    adjudicator: str,
    notes: str | None = None,
    store: EvidenceStore | None = None,
) -> dict[str, Any]:
    """Record a second-review adjudication decision."""
    if decision not in ADJUDICATION_STATUSES:
        raise ValueError(f"Invalid adjudication decision: {decision}")
    store = store or get_evidence_store()
    review = _require_review(store, review_id)
    if review["adjudication_status"] not in {"pending", "second_review"}:
        raise ValueError(
            f"Review {review_id} cannot be adjudicated from status {review['adjudication_status']}."
        )
    updated = store.update_adjudication(review_id, decision)
    if notes:
        updated = dict(updated)
        updated["adjudication_notes"] = notes
        updated["adjudicator"] = adjudicator
    return updated


def resolve_disagreement(
    review_id: str,
    *,
    resolution: str,
    adjudicator: str,
    store: EvidenceStore | None = None,
) -> dict[str, Any]:
    """Resolve a disagreement and mark the review approved for promotion."""
    store = store or get_evidence_store()
    review = _require_review(store, review_id)
    if review["adjudication_status"] not in {"second_review", "rejected"}:
        raise ValueError("Disagreement resolution requires second_review or rejected status.")
    updated = store.update_adjudication(review_id, "approved")
    updated = dict(updated)
    updated["disagreement_resolution"] = resolution
    updated["adjudicator"] = adjudicator
    return updated


def complete_promotion_workflow(
    review_id: str,
    *,
    lead_reviewer: str,
    notes: str | None = None,
    store: EvidenceStore | None = None,
) -> dict[str, Any]:
    """Run second review → approval → promotion for an expert review record."""
    from nip_m.evidence_store.promotion import promote_review

    store = store or get_evidence_store()
    review = _require_review(store, review_id)
    status = review["adjudication_status"]
    if status == "pending":
        store.update_adjudication(review_id, "second_review")
    elif status == "rejected":
        resolve_disagreement(
            review_id,
            resolution=notes or "Lead override after disagreement.",
            adjudicator=lead_reviewer,
            store=store,
        )
    elif status not in {"second_review", "approved"}:
        raise ValueError(f"Cannot complete promotion from status {status}.")

    current = _require_review(store, review_id)
    if current["adjudication_status"] == "second_review":
        store.update_adjudication(review_id, "approved")

    return promote_review(review_id, approved_by=lead_reviewer, notes=notes, store=store)
