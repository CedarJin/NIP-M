"""FoodCandidateSet schema — grounded candidates for an ingredient intent."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from nip_m.models.shared import Provenance


class FoodCandidate(BaseModel):
    """A single grounded food-database candidate."""

    model_config = ConfigDict(extra="ignore")

    candidate_id: str
    database: str  # fdc, off, nccdb, ...
    record_id: str
    description: str
    data_type: str | None = None
    snapshot_hash: str | None = None
    release: str | None = None
    source_tier: int = 1
    scores: dict[str, float] = Field(default_factory=dict)
    extra: dict[str, Any] = Field(default_factory=dict)


class FoodCandidateSet(BaseModel):
    """Candidate set returned for one ingredient intent."""

    model_config = ConfigDict(extra="ignore")

    schema_version: str = "FoodCandidateSet@0.6"
    node_id: str
    intent_id: str | None = None
    candidates: list[FoodCandidate] = Field(default_factory=list)
    unresolved_reason: str | None = None
    provenance: Provenance = Field(default_factory=Provenance)
