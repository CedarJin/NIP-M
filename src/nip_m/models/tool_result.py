"""ToolResult schema — common envelope returned by every tool."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from nip_m.models.shared import (
    CacheInfo,
    Provenance,
    StatusEnum,
    Usage,
)


class ToolError(BaseModel):
    """Structured error inside a ToolResult."""

    model_config = ConfigDict(extra="ignore")

    code: str
    message: str
    detail: dict[str, Any] = Field(default_factory=dict)


class ToolResult(BaseModel):
    """Common envelope returned by every T1–T11 tool.

    The `output` field carries the tool-specific payload as a dict or list.
    Callers should validate it against the tool's declared output schema.
    """

    model_config = ConfigDict(extra="ignore")

    schema_version: str = "ToolResult@0.6"
    status: StatusEnum = StatusEnum.SUCCESS
    output: Any = Field(default_factory=dict)
    errors: list[ToolError] = Field(default_factory=list)
    usage: Usage = Field(default_factory=Usage)
    cache: CacheInfo = Field(default_factory=CacheInfo)
    provenance: Provenance = Field(default_factory=Provenance)
    idempotency_key: str | None = None
    recommended_next_tool: str | None = None

    @property
    def is_ok(self) -> bool:
        return self.status in {StatusEnum.SUCCESS, StatusEnum.PARTIAL}
