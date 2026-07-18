"""T1 normalize_product_context — baseline implementation."""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING

import yaml

from nip_m.models.product_context import ProductContext
from nip_m.models.shared import BasisEnum, ServingSpec, ToolContext
from nip_m.models.tool_result import ToolResult
from nip_m.tools.common import error_result, ok_result

if TYPE_CHECKING:
    from nip_m.tools.normalize_product_context.contract import Input

_REGISTRY_PATH = Path(__file__).resolve().parents[2] / "registry" / "rule_sets.yaml"

# Mass units and their conversion to grams.
_MASS_UNITS: dict[str, float] = {
    "g": 1.0,
    "gram": 1.0,
    "grams": 1.0,
    "mg": 0.001,
    "mcg": 0.000001,
    "kg": 1000.0,
    "oz": 28.3495,
    "ounce": 28.3495,
    "ounces": 28.3495,
}

# Volume units and their conversion to milliliters.
_VOLUME_UNITS: dict[str, float] = {
    "ml": 1.0,
    "milliliter": 1.0,
    "milliliters": 1.0,
    "l": 1000.0,
    "liter": 1000.0,
    "liters": 1000.0,
    "fl oz": 29.5735,
    "fl_oz": 29.5735,
    "fluid ounce": 29.5735,
    "fluid ounces": 29.5735,
    "cup": 240.0,
    "cups": 240.0,
    "tbsp": 15.0,
    "tablespoon": 15.0,
    "tablespoons": 15.0,
    "tsp": 5.0,
    "teaspoon": 5.0,
    "teaspoons": 5.0,
}

# Pre-compiled pattern: number + optional unit, inside or outside parentheses.
_TOKEN_RE = re.compile(
    r"(?P<value>\d+(?:\.\d+)?)\s*(?P<unit>[a-zA-Z_\s]+?)(?:\)|\s|$)",
    re.IGNORECASE,
)


def _load_density_table() -> dict[str, float]:
    with _REGISTRY_PATH.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    entries = data.get("registry", {}).get("entries", [])
    for entry in entries:
        if entry.get("id") == "US_DENSITY_TABLE_V1":
            return dict(entry.get("parameters", {}).get("densities_g_per_mL", {"default": 1.0}))
    return {"default": 1.0}


def _normalize_unit(unit: str) -> str:
    return unit.lower().strip().replace(".", "").replace("_", " ")


def _parse_serving_tokens(text: str) -> tuple[float | None, str | None, float | None, str | None]:
    """Scan text for mass and volume tokens.

    Returns (mass_g, mass_unit, volume_ml, volume_unit). Most specific token wins.
    """
    mass_g: float | None = None
    mass_unit: str | None = None
    volume_ml: float | None = None
    volume_unit: str | None = None

    for match in _TOKEN_RE.finditer(text):
        value = float(match.group("value"))
        raw_unit = match.group("unit").strip()
        # Normalize multi-word units first (fl oz, fluid ounce).
        normalized = _normalize_unit(raw_unit)
        if normalized in _VOLUME_UNITS and normalized not in _MASS_UNITS:
            volume_ml = value * _VOLUME_UNITS[normalized]
            volume_unit = normalized
        elif normalized in _MASS_UNITS:
            mass_g = value * _MASS_UNITS[normalized]
            mass_unit = normalized
        else:
            # Try again after collapsing spaces (e.g. "fl_oz" or "floz").
            collapsed = normalized.replace(" ", "")
            if collapsed in _MASS_UNITS:
                mass_g = value * _MASS_UNITS[collapsed]
                mass_unit = collapsed
            elif collapsed in _VOLUME_UNITS:
                volume_ml = value * _VOLUME_UNITS[collapsed]
                volume_unit = collapsed

    return mass_g, mass_unit, volume_ml, volume_unit


def _resolve_serving(
    serving_text: str,
    category: str | None,
    servings_per_container: float | None,
) -> ServingSpec:
    """Resolve serving mass and volume from text using registry density table."""
    density_table = _load_density_table()
    mass_g, mass_unit, volume_ml, volume_unit = _parse_serving_tokens(serving_text)

    mass_resolution = "unresolved_mass_conversion"
    density_source: str | None = None
    declared_mass_g = mass_g
    declared_volume_ml = volume_ml

    if mass_g is not None:
        mass_resolution = "declared_mass_available"
        density_source = None
    elif volume_ml is not None:
        category_key = (category or "default").lower()
        density = density_table.get(category_key, density_table.get("default", 1.0))
        declared_mass_g = volume_ml * density
        mass_resolution = "validated_category_density"
        density_source = f"US_DENSITY_TABLE_V1:{category_key}:{density}"

    return ServingSpec(
        serving_size_text=serving_text,
        declared_mass_g=declared_mass_g,
        declared_volume_ml=declared_volume_ml,
        servings_per_container=servings_per_container,
        mass_resolution=mass_resolution,
        density_source=density_source,
    )


def run(input: Input, ctx: ToolContext) -> ToolResult:
    try:
        serving = _resolve_serving(
            input.serving_size_text,
            input.category,
            input.servings_per_container,
        )
        product = ProductContext(
            product_name=input.product_name,
            brand=input.brand,
            category=input.category,
            ingredient_text=input.ingredient_text,
            declared_panel=input.declared_panel,
            serving=serving,
            declared_basis=BasisEnum.PER_SERVING,
            declared_values=list(input.declared_panel),
            derived_values=None,
            image_refs=input.image_refs,
            provenance=ctx.provenance,
        )
        return ok_result("normalize_product_context", input.model_dump(), ctx, product.model_dump())
    except Exception as exc:  # noqa: BLE001
        return error_result(
            "normalize_product_context",
            input.model_dump(),
            ctx,
            code="NORMALIZE_MASS_CONVERSION_FAILED",
            message=str(exc),
            detail={"serving_size_text": input.serving_size_text},
        )
