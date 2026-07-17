"""MappedIngredientGraph schema — final mapping before Solver evaluation."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from nip_m.models.food_candidate_set import FoodCandidate
from nip_m.models.ingredient_intent import IngredientIntent
from nip_m.models.product_context import ProductContext
from nip_m.models.shared import Interval, Provenance, TransformationModel


class SelectedCandidate(BaseModel):
    """A selected candidate for one ingredient node."""

    model_config = ConfigDict(extra="ignore")

    node_id: str
    candidate_id: str
    candidate: FoodCandidate | None = None
    selection_reason: str | None = None


class LabelConstraint(BaseModel):
    """A constraint derived from the label or regulations."""

    model_config = ConfigDict(extra="ignore")

    constraint_id: str
    kind: str  # order, percentage, rounding, regulatory_tolerance, model_slack
    scope: list[str] = Field(default_factory=list)
    interval: Interval | None = None
    rule_id: str | None = None
    direction: str | None = None
    notes: str | None = None


class MappingFeedback(BaseModel):
    """Feedback produced by the Solver to guide remapping."""

    model_config = ConfigDict(extra="ignore")

    implicated_nodes: list[str] = Field(default_factory=list)
    candidate_penalties: dict[str, float] = Field(default_factory=dict)
    implicated_nutrients: list[str] = Field(default_factory=list)
    directional_evidence: dict[str, Any] = Field(default_factory=dict)


class MappedIngredientGraph(BaseModel):
    """Final mapping graph handed to T10 and the Solver adapter."""

    model_config = ConfigDict(extra="ignore")

    schema_version: str = "MappedIngredientGraph@0.6"
    product_context: ProductContext
    intents: list[IngredientIntent] = Field(default_factory=list)
    selections: list[SelectedCandidate] = Field(default_factory=list)
    constraints: list[LabelConstraint] = Field(default_factory=list)
    transformations: list[TransformationModel] = Field(default_factory=list)
    mapping_feedback: MappingFeedback | None = None
    candidate_alternatives: dict[str, list[FoodCandidate]] = Field(default_factory=dict)
    provenance: Provenance = Field(default_factory=Provenance)
