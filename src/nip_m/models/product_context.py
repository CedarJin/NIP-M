"""ProductContext schema — normalized label context."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from nip_m.models.shared import (
    BasisEnum,
    DeclaredValue,
    Provenance,
    ServingSpec,
)


class ProductContext(BaseModel):
    """Normalized product context derived from a raw food label.

    Declared values are preserved verbatim; derived values are optional and
    must carry the rule_id that produced them.
    """

    model_config = ConfigDict(extra="ignore")

    schema_version: str = "ProductContext@0.6"
    product_name: str | None = None
    brand: str | None = None
    category: str | None = None
    ingredient_text: str | None = None
    declared_panel: list[DeclaredValue] = Field(default_factory=list)
    serving: ServingSpec | None = None
    declared_basis: BasisEnum = BasisEnum.PER_SERVING
    declared_values: list[DeclaredValue] = Field(default_factory=list)
    derived_values: list[DeclaredValue] | None = None
    image_refs: list[str] = Field(default_factory=list)
    extra: dict[str, Any] = Field(default_factory=dict)
    provenance: Provenance = Field(default_factory=Provenance)
