"""NuSol-T Solver adapter for NIP-M.

Maps a MappedIngredientGraph to a NuSol-T SolveDocument and invokes the solver.
"""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

import yaml

from nip_m.adapters.databases.fdc import get_fdc_adapter
from nip_m.models.mapped_ingredient_graph import LabelConstraint, MappedIngredientGraph
from nip_m.models.shared import UnitEnum

_NUTRIENTS = ["energy_kcal", "protein_g", "fat_g", "carbohydrate_g"]
_FDC_TO_NUSOL = {
    "1003": "protein_g",
    "1004": "fat_g",
    "1005": "carbohydrate_g",
    "1008": "energy_kcal",
    "2047": "energy_kcal",
    "2048": "energy_kcal",
}
_NUTRIENT_ALIASES = {
    "calorie": "energy_kcal",
    "calories": "energy_kcal",
    "energy": "energy_kcal",
    "protein": "protein_g",
    "total fat": "fat_g",
    "fat": "fat_g",
    "total carbohydrate": "carbohydrate_g",
    "carbohydrate": "carbohydrate_g",
    "carb": "carbohydrate_g",
    "carbs": "carbohydrate_g",
}


def _to_nusol_id(text: str) -> str:
    cleaned = text.lower().replace(" ", "_").replace("(", "").replace(")", "")
    cleaned = "".join(ch for ch in cleaned if ch.isalnum() or ch == "_")
    cleaned = cleaned.strip("_")
    return cleaned[:64] if cleaned else "ingredient"


def _composition_from_candidate(candidate: Any) -> dict[str, float]:
    adapter = get_fdc_adapter()
    nutrients = adapter.get_nutrients(candidate.record_id, candidate.release)
    profile = dict.fromkeys(_NUTRIENTS, 0.0)
    for nutrient_id, amount in nutrients.items():
        mapped = _FDC_TO_NUSOL.get(str(nutrient_id))
        if mapped and amount is not None:
            profile[mapped] = float(amount)
    return profile


def _node_map(graph: MappedIngredientGraph) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for sel in graph.selections:
        if not sel.candidate:
            continue
        mapping[_to_nusol_id(sel.candidate.description)] = sel.node_id
    return mapping


def _declared_value_nutrient(dv: Any) -> str | None:
    phrase = str(getattr(dv, "source_phrase", "") or "").lower()
    for alias, nutrient_id in _NUTRIENT_ALIASES.items():
        if alias in phrase:
            return nutrient_id
    if str(dv.unit) == UnitEnum.KCAL.value:
        return "energy_kcal"
    return None


def _observations_from_constraints(graph: MappedIngredientGraph) -> list[dict[str, Any]]:
    observations: list[dict[str, Any]] = []
    declared = {
        str(dv.unit): dv
        for dv in graph.product_context.declared_values
        if isinstance(dv.value, (int, float))
    }

    for constraint in graph.constraints:
        if constraint.kind != "regulatory_tolerance" or constraint.interval is None:
            continue
        scope = constraint.scope[0] if constraint.scope else "energy_kcal"
        nutrient_id = "energy_kcal"
        unit = "kcal"
        dv = declared.get(UnitEnum.KCAL.value)
        if scope.startswith("vitamin") or scope.endswith("_mcg"):
            nutrient_id = "vitamin_d_mcg"
            unit = "mcg"
            dv = declared.get(UnitEnum.MCG.value)
        elif scope == "sodium_mg" or "sodium" in scope:
            nutrient_id = "sodium_mg"
            unit = "mg"
            dv = declared.get(UnitEnum.MG.value)
        elif scope.startswith("nutrient_") and dv is None:
            dv = declared.get(scope.replace("nutrient_", ""))
        if dv is None and nutrient_id == "energy_kcal":
            dv = declared.get(UnitEnum.KCAL.value)
        if dv is None or not isinstance(dv.value, (int, float)):
            continue
        if nutrient_id not in _NUTRIENTS:
            continue
        lower = constraint.interval.lower
        upper = constraint.interval.upper
        if constraint.direction == "at_least" and lower is None and upper is not None:
            lower = float(dv.value) * 0.8
        if lower is None:
            lower = float(dv.value) * 0.8
        if upper is None:
            upper = float(dv.value) * 1.2
        observations.append(
            {
                "nutrient": nutrient_id,
                "interval": [lower, upper],
                "unit": unit,
            }
        )
    if observations:
        return observations

    for dv in graph.product_context.declared_values:
        if not isinstance(dv.value, (int, float)):
            continue
        unit_str = str(dv.unit)
        if unit_str not in (
            UnitEnum.KCAL.value,
            UnitEnum.G.value,
            UnitEnum.MG.value,
            UnitEnum.MCG.value,
        ):
            continue
        declared_nutrient_id = _declared_value_nutrient(dv)
        if declared_nutrient_id is None or declared_nutrient_id not in _NUTRIENTS:
            continue
        margin = float(dv.value) * 0.2
        observations.append(
            {
                "nutrient": declared_nutrient_id,
                "interval": [float(dv.value) - margin, float(dv.value) + margin],
                "unit": unit_str if unit_str != UnitEnum.KCAL.value else "kcal",
            }
        )
    return observations


def build_solve_document(graph: MappedIngredientGraph) -> dict[str, Any]:
    ingredients: list[dict[str, Any]] = []
    composition_values: dict[str, list[float]] = {}

    for sel in graph.selections:
        if not sel.candidate:
            continue
        nusol_id = _to_nusol_id(sel.candidate.description)
        ingredients.append(
            {
                "id": nusol_id,
                "name": sel.candidate.description,
                "declaration_position": len(ingredients),
                "declaration_group": "main",
            }
        )
        profile = _composition_from_candidate(sel.candidate)
        composition_values[nusol_id] = [profile.get(n, 0.0) for n in _NUTRIENTS]

    return {
        "schema_version": "1.0-draft",
        "problem_id": graph.product_context.product_name or "nip_m_mapping",
        "basis": {
            "ingredient_mass": "input_fraction",
            "nutrient_amount": "per_100g_finished_product",
        },
        "ingredients": ingredients,
        "composition": {
            "source": "inline",
            "nutrients": [
                {"id": n, "unit": "kcal" if n == "energy_kcal" else "g"} for n in _NUTRIENTS
            ],
            "values": composition_values,
        },
        "observations": _observations_from_constraints(graph),
        "model": {"type": "linear_mixing"},
        "variables": {
            "ingredient_fractions": {"lower": 0.0, "upper": 1.0},
        },
        "constraints": [
            {"id": "mass_balance", "type": "mass_balance", "mode": "hard"},
            {"id": "label_fit", "type": "nutrient_interval", "mode": "soft", "weight": 10.0},
        ],
        "solver": {
            "point": {"backend": "scipy_slsqp"},
            "bounds": {"backend": "highs_lp"},
        },
        "output": {
            "path": "output/nip_m_smoke.json",
            "include": ["point_estimate", "feasible_bounds"],
        },
    }


def evaluate(graph: MappedIngredientGraph) -> dict[str, Any]:
    import nusol

    doc = build_solve_document(graph)
    with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False) as fh:
        yaml.safe_dump(doc, fh, sort_keys=False)
        path = Path(fh.name)
    try:
        result = dict(nusol.solve(str(path)))
        result["node_fractions"] = _fractions_to_nodes(result.get("fractions", {}), graph)
        return result
    finally:
        path.unlink(missing_ok=True)


def _fractions_to_nodes(
    fractions: dict[str, float], graph: MappedIngredientGraph
) -> dict[str, float]:
    reverse = _node_map(graph)
    mapped: dict[str, float] = {}
    for nusol_id, fraction in fractions.items():
        node_id = reverse.get(nusol_id)
        if node_id is not None:
            mapped[node_id] = float(fraction)
    return mapped


def tolerance_budget_usage(result: dict[str, Any]) -> float:
    diagnostics = result.get("constraint_diagnostics") or []
    penalties = [float(item.get("weighted_penalty", 0.0) or 0.0) for item in diagnostics]
    if not penalties:
        return 0.0
    return min(sum(penalties) / 10.0, 1.0)


def solver_feasible(result: dict[str, Any]) -> bool:
    status = str(result.get("status", "")).lower()
    return bool(result.get("success")) or status in {"optimal", "feasible", "success"}


def attach_constraints(
    graph: MappedIngredientGraph, constraints: list[dict[str, Any]]
) -> MappedIngredientGraph:
    parsed = [LabelConstraint.model_validate(item) for item in constraints]
    return graph.model_copy(update={"constraints": parsed})
