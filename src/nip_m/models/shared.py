"""Shared Pydantic primitives used across NIP-M schemas and tools."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class StatusEnum(StrEnum):
    """Canonical status values returned inside ToolResult."""

    SUCCESS = "success"
    PARTIAL = "partial"
    ABSTAIN = "abstain"
    ERROR = "error"


class RelationEnum(StrEnum):
    """Relationship between a displayed value and the true quantity."""

    EQ = "eq"
    LE = "le"
    GE = "ge"
    LT = "lt"
    GT = "gt"
    BETWEEN = "between"
    APPROX = "approx"


class BasisEnum(StrEnum):
    """Common bases for declared or derived nutrient values."""

    PER_SERVING = "per_serving"
    PER_100G = "per_100g"
    PER_100ML = "per_100ml"
    PER_RACC = "per_racc"
    PER_CONTAINER = "per_container"
    UNKNOWN = "unknown"


class UnitEnum(StrEnum):
    """Canonical units for mass, volume, and energy."""

    G = "g"
    MG = "mg"
    MCG = "mcg"
    ML = "mL"
    OZ = "oz"
    FL_OZ = "fl_oz"
    KCAL = "kcal"
    KJ = "kJ"
    PERCENT = "percent"


class Interval(BaseModel):
    """A numeric interval with optional lower/upper bounds."""

    model_config = ConfigDict(extra="ignore", frozen=False)

    lower: float | None = None
    upper: float | None = None
    relation: RelationEnum = RelationEnum.BETWEEN
    basis: BasisEnum = BasisEnum.PER_SERVING
    rule_id: str | None = None
    source_phrase: str | None = None

    def is_empty(self) -> bool:
        return self.lower is None and self.upper is None


class DeclaredValue(BaseModel):
    """A value exactly as it appears on the label."""

    model_config = ConfigDict(extra="ignore")

    value: float | str | None = None
    unit: UnitEnum | str
    basis: BasisEnum = BasisEnum.PER_SERVING
    source_phrase: str | None = None


class ServingSpec(BaseModel):
    """Serving-size declaration and resolved mass/volume."""

    model_config = ConfigDict(extra="ignore")

    serving_size_text: str
    declared_mass_g: float | None = None
    declared_volume_ml: float | None = None
    servings_per_container: float | None = None
    mass_resolution: str = "declared_mass_available"
    density_source: str | None = None


class Provenance(BaseModel):
    """Provenance bundle carried in ToolResult and ToolContext."""

    model_config = ConfigDict(extra="ignore")

    source: str = "nip_m"
    impl_version: str = "0.6.0"
    model_version: str | None = None
    db_release: str | None = None
    ruleset_version: str = "US_FDA_RULESET@0.6.0"
    prompt_version: str | None = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class Usage(BaseModel):
    """Resource usage counters for a tool invocation."""

    model_config = ConfigDict(extra="ignore")

    cpu_seconds: float = 0.0
    wall_seconds: float = 0.0
    db_queries: int = 0
    solver_runs: int = 0
    llm_calls: int = 0
    tokens_input: int = 0
    tokens_output: int = 0


class CacheInfo(BaseModel):
    """Cache metadata for a tool invocation."""

    model_config = ConfigDict(extra="ignore")

    hit: bool = False
    key: str | None = None


class ToolContext(BaseModel):
    """Context passed to every tool run function."""

    model_config = ConfigDict(extra="ignore")

    trace_id: str
    request_id: str | None = None
    provenance: Provenance = Field(default_factory=Provenance)
    config_overrides: dict[str, Any] = Field(default_factory=dict)


class TransformationModel(BaseModel):
    """State transformation applied to an ingredient or recipe node."""

    model_config = ConfigDict(extra="ignore")

    model_id: str
    source_state: str
    target_state: str
    applies_to_scope: str = "node"  # node | recipe
    solver_role: str = "variable"  # variable | fixed_prior
    water_balance_policy: str = "counted_once"
    variables: dict[str, Interval] = Field(default_factory=dict)
    provenance: Provenance = Field(default_factory=Provenance)


def canonical_json(obj: Any) -> str:
    """Return a stable, compact JSON representation for idempotency hashing."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)


def compute_idempotency_key(
    tool: str,
    input_data: Any,
    provenance: Provenance,
) -> str:
    """Compute the idempotency key for a tool invocation.

    The key covers tool name, canonical input, implementation version,
    model version, database release, and ruleset version.
    """
    payload = {
        "tool": tool,
        "input": input_data,
        "impl_version": provenance.impl_version,
        "model_version": provenance.model_version,
        "db_release": provenance.db_release,
        "ruleset_version": provenance.ruleset_version,
    }
    digest = hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()
    return digest
