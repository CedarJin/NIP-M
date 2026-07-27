"""LLM parser adapter — deterministic stub for Phase 1.

Delegates to the rule-based baseline parser and overrides provenance
to mark results as coming from the LLM adapter path. This enables the
T3 compare_candidates smoke test without requiring an API key or
model endpoint.

When a real LLM backend is wired in (Phase 4 / A1-A4), replace the
stub internals with a schema-constrained JSON-mode call over the
OpenAI-compatible protocol. The function signature and return type
must remain unchanged.
"""

from __future__ import annotations

from nip_m.models.product_context import ProductContext
from nip_m.models.shared import Provenance, ToolContext
from nip_m.models.tool_result import ToolResult
from nip_m.tools.common import error_result, ok_result
from nip_m.tools.parse_ingredient_label.baseline import parse_text


def run(product_context: ProductContext, ctx: ToolContext) -> ToolResult:
    """Parse ingredient text using an LLM-backed parser (stub).

    Phase 1: delegates to the deterministic baseline and tags the
    provenance with ``model_version="llm-stub"`` so that downstream
    T3 compare_candidates can distinguish the two parsers.

    Phase 4 (planned): replace with a provider-agnostic LLM call that
    returns a Pydantic-validated IngredientTree via JSON mode.
    """
    try:
        text = product_context.ingredient_text or ""
        if not text:
            return error_result(
                "parse_ingredient_label",
                {"product_context": product_context.model_dump()},
                ctx,
                code="TREE_VALIDATION_FAILED",
                message="No ingredient_text provided in ProductContext.",
            )

        tree = parse_text(text)

        # Tag provenance to distinguish from the rule parser.
        llm_provenance = Provenance(
            source="nip_m.tools.parse_ingredient_label.adapters.llm",
            impl_version=ctx.provenance.impl_version,
            model_version="llm-stub",
            db_release=ctx.provenance.db_release,
            ruleset_version=ctx.provenance.ruleset_version,
        )
        tree.provenance = llm_provenance

        return ok_result(
            "parse_ingredient_label",
            {"product_context": product_context.model_dump()},
            ctx,
            tree.model_dump(),
        )
    except Exception as exc:  # noqa: BLE001
        return error_result(
            "parse_ingredient_label",
            {"product_context": product_context.model_dump()},
            ctx,
            code="TREE_VALIDATION_FAILED",
            message=str(exc),
        )
