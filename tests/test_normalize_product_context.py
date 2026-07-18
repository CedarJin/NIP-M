"""T1 normalize_product_context tests."""

from __future__ import annotations

import pytest

from nip_m.models.shared import BasisEnum, ToolContext
from nip_m.tools.normalize_product_context.contract import Input, run


@pytest.fixture
def ctx() -> ToolContext:
    return ToolContext(trace_id="t1-test")


@pytest.mark.parametrize(
    ("serving_text", "expected_mass", "expected_volume", "expected_resolution"),
    [
        ("1 slice (38g)", 38.0, None, "declared_mass_available"),
        ("100g", 100.0, None, "declared_mass_available"),
        ("8 fl oz (240mL)", None, 240.0, "validated_category_density"),
        ("1 cup (240mL)", None, 240.0, "validated_category_density"),
        ("1 oz", 28.3495, None, "declared_mass_available"),
        ("about 12 crackers (28g)", 28.0, None, "declared_mass_available"),
    ],
)
def test_serving_size_resolution(
    ctx: ToolContext,
    serving_text: str,
    expected_mass: float | None,
    expected_volume: float | None,
    expected_resolution: str,
) -> None:
    result = run(
        Input(category="bread", serving_size_text=serving_text),
        ctx,
    )
    assert result.is_ok
    serving = result.output["serving"]
    if expected_mass is not None:
        assert serving["declared_mass_g"] == pytest.approx(expected_mass, rel=1e-3)
    if expected_volume is not None:
        assert serving["declared_volume_ml"] == pytest.approx(expected_volume, rel=1e-3)
    assert serving["mass_resolution"] == expected_resolution


def test_density_conversion_records_source(ctx: ToolContext) -> None:
    result = run(
        Input(category="beverage", serving_size_text="8 fl oz (240mL)"),
        ctx,
    )
    assert result.is_ok
    serving = result.output["serving"]
    assert serving["mass_resolution"] == "validated_category_density"
    assert serving["density_source"].startswith("US_DENSITY_TABLE_V1")


def test_unknown_category_uses_default_density(ctx: ToolContext) -> None:
    result = run(
        Input(category="unknown_category", serving_size_text="100mL"),
        ctx,
    )
    assert result.is_ok
    serving = result.output["serving"]
    assert serving["declared_mass_g"] == pytest.approx(100.0, rel=1e-3)
    assert serving["mass_resolution"] == "validated_category_density"


def test_unresolved_serving(ctx: ToolContext) -> None:
    result = run(
        Input(category="bread", serving_size_text="1 slice"),
        ctx,
    )
    assert result.is_ok
    serving = result.output["serving"]
    assert serving["mass_resolution"] == "unresolved_mass_conversion"
    assert serving["declared_mass_g"] is None
    assert serving["declared_volume_ml"] is None


def test_declared_basis_per_serving(ctx: ToolContext) -> None:
    result = run(Input(serving_size_text="1 slice (38g)"), ctx)
    assert result.is_ok
    assert result.output["declared_basis"] == BasisEnum.PER_SERVING.value


def test_servings_per_container_is_preserved(ctx: ToolContext) -> None:
    result = run(Input(serving_size_text="1 slice (38g)", servings_per_container=12), ctx)
    assert result.is_ok
    assert result.output["serving"]["servings_per_container"] == 12
