"""Regulatory group parsing tests."""

from __future__ import annotations

from nip_m.tools.parse_ingredient_label.baseline import parse_text


def test_two_percent_group_parsed() -> None:
    text = "INGREDIENTS: OATS, WATER. CONTAINS 2% OR LESS OF: SALT, CALCIUM CARBONATE."
    tree = parse_text(text)
    assert len(tree.groups) == 1
    group = tree.groups[0]
    assert group.kind == "two_percent_or_less"
    assert {n.text for n in tree.nodes if n.group_id == group.group_id} == {
        "SALT",
        "CALCIUM CARBONATE",
    }


def test_vitamins_minerals_group_parsed() -> None:
    text = "INGREDIENTS: WATER. VITAMINS AND MINERALS: VITAMIN D, CALCIUM CARBONATE."
    tree = parse_text(text)
    assert len(tree.groups) == 1
    group = tree.groups[0]
    assert group.kind == "vitamins_and_minerals"


def test_group_members_have_two_percent_declaration_group() -> None:
    text = "INGREDIENTS: OATS. CONTAINS 2% OR LESS OF: SALT."
    tree = parse_text(text)
    salt = next(n for n in tree.nodes if n.text == "SALT")
    assert salt.declaration_group == "two_percent_or_less"
    assert salt.percentage is not None
    assert salt.percentage.interval.upper == 0.02


def test_regulatory_and_model_slack_are_not_merged() -> None:
    from nip_m.models.product_context import ProductContext
    from nip_m.models.shared import BasisEnum, DeclaredValue, UnitEnum
    from nip_m.tools.resolve_label_constraints.rules import resolve_constraints

    product = ProductContext(
        declared_values=[
            DeclaredValue(value=140, unit=UnitEnum.MG, basis=BasisEnum.PER_SERVING),
        ]
    )
    constraints = resolve_constraints(product)
    kinds = [
        item["kind"]
        for item in constraints
        if item["scope"] == ["sodium_mg"] or "sodium" in item["scope"][0]
    ]
    assert "regulatory_tolerance" in kinds or any(
        c["kind"] == "regulatory_tolerance" for c in constraints
    )
    assert any(c["kind"] == "model_slack" for c in constraints)
    assert all(c["kind"] != "combined_tolerance" for c in constraints)
