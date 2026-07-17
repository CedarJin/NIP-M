"""Common helpers for NIP-M tool baseline implementations."""

from __future__ import annotations

from typing import Any

from nip_m.models.shared import (
    Provenance,
    StatusEnum,
    ToolContext,
    Usage,
    compute_idempotency_key,
)
from nip_m.models.tool_result import ToolError, ToolResult


def _base_result(
    tool: str,
    input_data: Any,
    ctx: ToolContext,
) -> ToolResult:
    return ToolResult(
        provenance=Provenance(
            source=f"nip_m.tools.{tool}",
            impl_version=ctx.provenance.impl_version,
            model_version=ctx.provenance.model_version,
            db_release=ctx.provenance.db_release,
            ruleset_version=ctx.provenance.ruleset_version,
        ),
        usage=Usage(),
        idempotency_key=compute_idempotency_key(tool, input_data, ctx.provenance),
    )


def ok_result(
    tool: str,
    input_data: Any,
    ctx: ToolContext,
    output: Any,
) -> ToolResult:
    result = _base_result(tool, input_data, ctx)
    result.status = StatusEnum.SUCCESS
    result.output = output
    return result


def partial_result(
    tool: str,
    input_data: Any,
    ctx: ToolContext,
    output: Any,
    errors: list[ToolError],
) -> ToolResult:
    result = _base_result(tool, input_data, ctx)
    result.status = StatusEnum.PARTIAL
    result.output = output
    result.errors = errors
    return result


def abstain_result(
    tool: str,
    input_data: Any,
    ctx: ToolContext,
    code: str,
    message: str,
    recommended_next_tool: str | None = None,
    detail: dict[str, Any] | None = None,
) -> ToolResult:
    result = _base_result(tool, input_data, ctx)
    result.status = StatusEnum.ABSTAIN
    result.errors = [ToolError(code=code, message=message, detail=detail or {})]
    result.recommended_next_tool = recommended_next_tool
    return result


def error_result(
    tool: str,
    input_data: Any,
    ctx: ToolContext,
    code: str,
    message: str,
    detail: dict[str, Any] | None = None,
) -> ToolResult:
    result = _base_result(tool, input_data, ctx)
    result.status = StatusEnum.ERROR
    result.errors = [ToolError(code=code, message=message, detail=detail or {})]
    return result
