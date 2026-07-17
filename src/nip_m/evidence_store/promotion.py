"""Expert review promotion workflow."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from nip_m.evidence_store.constants import PROMOTION_TARGETS
from nip_m.evidence_store.store import EvidenceStore, get_evidence_store


def _promotion_id() -> str:
    return f"prom_{uuid4().hex[:12]}"


def promote_review(
    review_id: str,
    *,
    approved_by: str,
    store: EvidenceStore | None = None,
    notes: str | None = None,
) -> dict[str, Any]:
    """Promote an approved expert review into the appropriate evidence asset queue."""
    store = store or get_evidence_store()
    review = store.get_review(review_id)
    if review is None:
        raise KeyError(f"Review not found: {review_id}")
    if review["adjudication_status"] != "approved":
        raise ValueError("Review must be approved before promotion.")

    target_asset = PROMOTION_TARGETS[review["evidence_scope"]]
    promotion = {
        "promotion_id": _promotion_id(),
        "review_id": review_id,
        "target_asset": target_asset,
        "promotion_status": "queued",
        "promoted_payload": {
            "decision": review["decision"],
            "reviewed_object": review["reviewed_object"],
            "evidence_scope": review["evidence_scope"],
        },
        "approved_by": approved_by,
        "promoted_at": datetime.now(UTC).isoformat(),
        "notes": notes,
    }
    saved = store.save_promotion(promotion)
    store.update_adjudication(review_id, "promoted")
    return saved
