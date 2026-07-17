"""Rule-driven constraint generation for T9."""

from __future__ import annotations

from typing import Any

from nip_m.models.ingredient_intent import IngredientIntent
from nip_m.models.ingredient_tree import IngredientTree
from nip_m.models.product_context import ProductContext
from nip_m.models.shared import BasisEnum, DeclaredValue, Interval, RelationEnum, UnitEnum
from nip_m.policies_loader import load_solver_feedback
from nip_m.registry_loader import rule_entry

_CLASS_I_NUTRIENTS = {
    "vitamin_d",
    "vitamin_c",
    "vitamin_a",
    "vitamin_e",
    "vitamin_b1",
    "vitamin_b2",
    "vitamin_b6",
    "vitamin_b12",
    "calcium_carbonate",
    "iron",
    "potassium",
    "magnesium",
    "zinc",
    "fiber",
    "protein",
}

_UNIT_RULE = {
    UnitEnum.KCAL: "US_FDA_ROUNDING_ENERGY_V1",
    UnitEnum.G: "US_FDA_ROUNDING_CARB_PROTEIN_V1",
    UnitEnum.MG: "US_FDA_ROUNDING_SODIUM_V1",
    UnitEnum.MCG: "US_FDA_ROUNDING_CARB_PROTEIN_V1",
}


def _rounding_band(value: float, rule_id: str) -> tuple[float, float]:
    rule = rule_entry(rule_id)
    params = (rule or {}).get("parameters", {})
    if rule_id == "US_FDA_ROUNDING_ENERGY_V1":
        if value < params.get("zero_threshold", 5):
            return 0.0, params.get("zero_threshold", 5)
        if value <= 50:
            return 5.0, 5.0
        return 10.0, 10.0
    if rule_id == "US_FDA_ROUNDING_SODIUM_V1":
        if value < params.get("zero_threshold", 5):
            return 0.0, params.get("zero_threshold", 5)
        if value <= params.get("breakpoint", 140):
            return params.get("rounding_interval_low", 5.0), params.get(
                "rounding_interval_low", 5.0
            )
        return params.get("rounding_interval_high", 10.0), params.get(
            "rounding_interval_high", 10.0
        )
    if rule_id in {"US_FDA_ROUNDING_FAT_V1", "US_FDA_ROUNDING_SUGARS_V1"}:
        if value < params.get("zero_threshold", 0.5):
            return 0.0, params.get("zero_threshold", 0.5)
        return params.get("rounding_interval", 0.5), params.get("rounding_interval", 0.5)
    if value < params.get("zero_threshold", 0.5):
        return 0.0, params.get("zero_threshold", 0.5)
    return params.get("rounding_interval", 1.0), params.get("rounding_interval", 1.0)


def _nutrient_key(dv: DeclaredValue, *, concept: str | None = None) -> str:
    if concept in _CLASS_I_NUTRIENTS or (concept and "vitamin" in concept):
        return concept
    unit = str(dv.unit)
    if unit == UnitEnum.KCAL.value:
        return "energy_kcal"
    if unit == UnitEnum.MG.value:
        return "sodium_mg"
    if unit == UnitEnum.MCG.value:
        return "vitamin_d_mcg"
    return f"nutrient_{unit}"


def _declared_constraints(dv: DeclaredValue, *, concept: str | None = None) -> list[dict[str, Any]]:
    if not isinstance(dv.value, (int, float)):
        return []
    value = float(dv.value)
    rule_id = _UNIT_RULE.get(dv.unit, "US_FDA_ROUNDING_CARB_PROTEIN_V1")  # type: ignore[call-overload]
    if concept == "sodium_chloride" or str(dv.unit) == UnitEnum.MG.value:
        rule_id = "US_FDA_ROUNDING_SODIUM_V1"
    low_band, high_band = _rounding_band(value, rule_id)
    nutrient = _nutrient_key(dv, concept=concept)
    constraints: list[dict[str, Any]] = []

    constraints.append(
        {
            "constraint_id": f"rounding_{nutrient}",
            "kind": "rounding",
            "scope": [nutrient],
            "interval": Interval(
                lower=max(value - low_band, 0.0),
                upper=value + high_band,
                relation=RelationEnum.BETWEEN,
                basis=dv.basis,
                rule_id=rule_id,
            ).model_dump(),
            "rule_id": rule_id,
        }
    )

    if nutrient in _CLASS_I_NUTRIENTS or nutrient.startswith("vitamin") or "vitamin" in nutrient:
        class_rule = "US_FDA_TOLERANCE_CLASS_I_V1"
        margin = float((rule_entry(class_rule) or {}).get("parameters", {}).get("margin", 0.20))
        constraints.append(
            {
                "constraint_id": f"regulatory_{nutrient}",
                "kind": "regulatory_tolerance",
                "scope": [nutrient],
                "direction": "at_least",
                "interval": Interval(
                    lower=value * (1.0 - margin),
                    upper=None,
                    relation=RelationEnum.GE,
                    basis=dv.basis,
                    rule_id=class_rule,
                ).model_dump(),
                "rule_id": class_rule,
            }
        )
    else:
        class_rule = "US_FDA_TOLERANCE_CLASS_II_V1"
        margin = float((rule_entry(class_rule) or {}).get("parameters", {}).get("margin", 0.20))
        constraints.append(
            {
                "constraint_id": f"regulatory_{nutrient}",
                "kind": "regulatory_tolerance",
                "scope": [nutrient],
                "direction": "at_most",
                "interval": Interval(
                    lower=0.0,
                    upper=value * (1.0 + margin),
                    relation=RelationEnum.LE,
                    basis=dv.basis,
                    rule_id=class_rule,
                ).model_dump(),
                "rule_id": class_rule,
            }
        )

    slack_upper = float(load_solver_feedback().get("model_slack", {}).get("default_upper", 0.05))
    constraints.append(
        {
            "constraint_id": f"model_slack_{nutrient}",
            "kind": "model_slack",
            "scope": [nutrient],
            "interval": Interval(
                lower=0.0,
                upper=slack_upper,
                relation=RelationEnum.LE,
                basis=dv.basis,
            ).model_dump(),
            "rule_id": None,
        }
    )
    return constraints


def _tree_constraints(tree: IngredientTree) -> list[dict[str, Any]]:
    constraints: list[dict[str, Any]] = []
    for group in tree.groups:
        if group.kind == "two_percent_or_less":
            threshold = None
            for node_id in group.node_ids:
                node = next(n for n in tree.nodes if n.node_id == node_id)
                if node.percentage is not None and node.percentage.interval.upper is not None:
                    threshold = node.percentage.interval.upper
                    break
            if threshold is None:
                continue
            constraints.append(
                {
                    "constraint_id": f"low_amount_group_{group.group_id}",
                    "kind": "percentage",
                    "scope": group.node_ids,
                    "interval": Interval(
                        lower=0.0,
                        upper=threshold,
                        relation=RelationEnum.LE,
                        basis=BasisEnum.PER_100G,
                        rule_id="US_FDA_LOWAMOUNT_DECLARATION_V1",
                        source_phrase=group.intro_phrase,
                    ).model_dump(),
                    "rule_id": "US_FDA_LOWAMOUNT_DECLARATION_V1",
                }
            )

    for node in tree.nodes:
        if node.percentage is None:
            continue
        relation = node.percentage.relation
        if relation == "eq" or node.percentage.interval.lower == node.percentage.interval.upper:
            constraints.append(
                {
                    "constraint_id": f"explicit_percent_{node.node_id}",
                    "kind": "percentage",
                    "scope": [node.node_id],
                    "interval": node.percentage.interval.model_dump(),
                    "rule_id": "US_FDA_INGREDIENT_PERCENT_DECLARATION_V1",
                }
            )
    return constraints


def _fortificant_constraints(intents: list[IngredientIntent]) -> list[dict[str, Any]]:
    constraints: list[dict[str, Any]] = []
    for intent in intents:
        concept = intent.canonical_concept or ""
        if (
            concept not in _CLASS_I_NUTRIENTS
            and "vitamin" not in concept
            and "calcium" not in concept
        ):
            continue
        constraints.append(
            {
                "constraint_id": f"fortificant_{intent.node_id}",
                "kind": "directional_nutrient",
                "scope": [intent.node_id, concept],
                "direction": "at_least",
                "interval": Interval(
                    lower=0.0,
                    upper=1.0,
                    relation=RelationEnum.GE,
                    basis=BasisEnum.PER_SERVING,
                    rule_id="US_FDA_TOLERANCE_CLASS_I_V1",
                ).model_dump(),
                "rule_id": "US_FDA_TOLERANCE_CLASS_I_V1",
                "notes": "Fortificant carrier provides a real but usually loose mass-fraction ceiling; dose inferred directionally.",
            }
        )
    return constraints


def resolve_constraints(
    product: ProductContext,
    *,
    tree: IngredientTree | None = None,
    intents: list[IngredientIntent] | None = None,
) -> list[dict[str, Any]]:
    constraints: list[dict[str, Any]] = []
    concept_by_nutrient: dict[str, str | None] = {}
    if intents:
        for intent in intents:
            if intent.canonical_concept:
                concept_by_nutrient[intent.canonical_concept] = intent.canonical_concept

    for dv in product.declared_values:
        concept = None
        if str(dv.unit) == UnitEnum.MCG.value:
            concept = "vitamin_d"
        constraints.extend(_declared_constraints(dv, concept=concept))

    if tree is not None:
        constraints.extend(_tree_constraints(tree))
    if intents:
        constraints.extend(_fortificant_constraints(intents))

    constraints.append(
        {
            "constraint_id": "order_main_ingredients",
            "kind": "order",
            "scope": ["main"],
            "interval": Interval(
                lower=0.0,
                upper=1.0,
                relation=RelationEnum.BETWEEN,
                basis=BasisEnum.PER_100G,
            ).model_dump(),
            "rule_id": None,
            "notes": "Declaration order preserved for main ingredients.",
        }
    )
    return constraints
