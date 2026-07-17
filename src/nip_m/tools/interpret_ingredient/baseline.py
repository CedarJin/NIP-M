"""T4 interpret_ingredient — baseline implementation."""

from __future__ import annotations

from typing import TYPE_CHECKING

from nip_m.evidence_store.loader import load_food_form_rules, phrase_to_concept
from nip_m.models.ingredient_intent import IngredientIntent
from nip_m.models.shared import ToolContext
from nip_m.models.tool_result import ToolResult
from nip_m.tools.common import ok_result

if TYPE_CHECKING:
    from nip_m.tools.interpret_ingredient.contract import Input


def _apply_food_form_rules(text: str, state: dict) -> dict:
    lower = text.lower()
    for rule in load_food_form_rules():
        match = rule.get("match", {})
        includes = match.get("text_contains", [])
        excludes = match.get("text_excludes", [])
        if includes and not any(token.lower() in lower for token in includes):
            continue
        if excludes and any(token.lower() in lower for token in excludes):
            continue
        state.update(rule.get("state_profile", {}))
    return state


def _interpret_node(node_id: str, text: str) -> IngredientIntent:
    canonical = phrase_to_concept(text)
    state = _apply_food_form_rules(text, {})
    unresolved: list[str] = []
    if canonical is None:
        unresolved.append("canonical_concept")

    return IngredientIntent(
        node_id=node_id,
        canonical_concept=canonical,
        state_profile=state,
        unresolved_attributes=unresolved,
        query_hints={"source_text": text},
    )


def run(input: Input, ctx: ToolContext) -> ToolResult:
    intents = [_interpret_node(n.node_id, n.text) for n in input.tree.nodes]
    return ok_result(
        "interpret_ingredient",
        input.model_dump(),
        ctx,
        {"intents": [i.model_dump() for i in intents]},
    )
