"""IngredientIntent schema — semantic interpretation of an ingredient node."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from nip_m.models.shared import Provenance, TransformationModel


class IngredientIntent(BaseModel):
    """Semantic interpretation of one ingredient node.

    IngredientIntent deliberately contains no database IDs. Candidates are
    produced by T5 and validated by T6.
    """

    model_config = ConfigDict(extra="ignore")

    schema_version: str = "IngredientIntent@0.6"
    node_id: str
    canonical_concept: str | None = None
    lexical_variants: list[str] = Field(default_factory=list)
    state_profile: dict[str, Any] = Field(default_factory=dict)
    excluded_interpretations: list[str] = Field(default_factory=list)
    query_hints: dict[str, Any] = Field(default_factory=dict)
    unresolved_attributes: list[str] = Field(default_factory=list)
    transformations: list[TransformationModel] = Field(default_factory=list)
    provenance: Provenance = Field(default_factory=Provenance)
