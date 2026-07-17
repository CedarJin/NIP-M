"""IngredientTree schema — parsed ingredient list with spans and hierarchy."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from nip_m.models.shared import (
    BasisEnum,
    Interval,
    Provenance,
)


class CharSpan(BaseModel):
    """Half-open character span in the raw ingredient text."""

    model_config = ConfigDict(extra="ignore")

    start: int
    end: int

    def covers(self, other: CharSpan) -> bool:
        return self.start <= other.start and self.end >= other.end


class DeclaredPercentage(BaseModel):
    """Percentage declaration attached to a node or group."""

    model_config = ConfigDict(extra="ignore")

    displayed_value: float | None = None
    relation: str = "le"  # le, eq, ge, etc.
    interval: Interval = Field(default_factory=Interval)
    basis: BasisEnum = BasisEnum.PER_100G
    source_phrase: str | None = None


class IngredientNode(BaseModel):
    """A single ingredient node in the parsed tree."""

    model_config = ConfigDict(extra="ignore")

    node_id: str
    text: str
    span: CharSpan
    parent_id: str | None = None
    children_ids: list[str] = Field(default_factory=list)
    group_id: str | None = None
    declaration_group: str = "main"  # main | two_percent_or_less
    percentage: DeclaredPercentage | None = None
    markers: list[str] = Field(default_factory=list)
    role_hint: str | None = None
    extra: dict[str, Any] = Field(default_factory=dict)


class IngredientGroup(BaseModel):
    """A group of ingredient nodes (e.g. the two-percent-or-less group)."""

    model_config = ConfigDict(extra="ignore")

    group_id: str
    kind: str
    span: CharSpan
    node_ids: list[str] = Field(default_factory=list)
    intro_phrase: str | None = None


class AlternativeParse(BaseModel):
    """An alternative parse produced at an ambiguity point."""

    model_config = ConfigDict(extra="ignore")

    branch_id: str
    branch_reason: str
    nodes: list[IngredientNode] = Field(default_factory=list)
    groups: list[IngredientGroup] = Field(default_factory=list)


class IngredientTree(BaseModel):
    """Parsed ingredient list as a tree with character-level spans."""

    model_config = ConfigDict(extra="ignore")

    schema_version: str = "IngredientTree@0.6"
    raw_text: str
    nodes: list[IngredientNode] = Field(default_factory=list)
    groups: list[IngredientGroup] = Field(default_factory=list)
    unresolved_items: list[str] = Field(default_factory=list)
    alternative_parses: list[AlternativeParse] = Field(default_factory=list)
    provenance: Provenance = Field(default_factory=Provenance)
