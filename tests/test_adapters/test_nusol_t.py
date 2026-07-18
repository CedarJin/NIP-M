"""NuSol-T adapter smoke tests."""

from __future__ import annotations

import pytest

pytest.importorskip("nusol")

from nip_m.adapters.solvers.nusol_t.adapter import build_solve_document, evaluate  # noqa: E402
from nip_m.evidence_store.loader import bridge_entry  # noqa: E402
from nip_m.models.food_candidate_set import FoodCandidate  # noqa: E402
from nip_m.models.ingredient_intent import IngredientIntent  # noqa: E402
from nip_m.models.mapped_ingredient_graph import (  # noqa: E402
    MappedIngredientGraph,
    SelectedCandidate,
)
from nip_m.models.product_context import ProductContext  # noqa: E402
from nip_m.models.shared import BasisEnum, DeclaredValue, UnitEnum  # noqa: E402


def _candidate(concept_id: str, candidate_id: str) -> FoodCandidate:
    bridge = bridge_entry(concept_id)
    assert bridge is not None
    return FoodCandidate(
        candidate_id=candidate_id,
        database="fdc",
        record_id=bridge["record_id"],
        description=bridge["description"],
        data_type=bridge["data_type"],
        snapshot_hash=bridge["snapshot_hash"],
        release=bridge["release"],
        source_tier=1,
    )


def _build_graph() -> MappedIngredientGraph:
    return MappedIngredientGraph(
        product_context=ProductContext(
            product_name="Smoke Bread",
            declared_values=[
                DeclaredValue(value=120.0, unit=UnitEnum.KCAL, basis=BasisEnum.PER_SERVING),
            ],
        ),
        intents=[
            IngredientIntent(node_id="ing_000", canonical_concept="water"),
            IngredientIntent(node_id="ing_001", canonical_concept="wheat_flour"),
            IngredientIntent(node_id="ing_002", canonical_concept="sucrose"),
        ],
        selections=[
            SelectedCandidate(
                node_id="ing_000",
                candidate_id="cand_001",
                candidate=_candidate("water", "cand_001"),
            ),
            SelectedCandidate(
                node_id="ing_001",
                candidate_id="cand_002",
                candidate=_candidate("wheat_flour", "cand_002"),
            ),
            SelectedCandidate(
                node_id="ing_002",
                candidate_id="cand_003",
                candidate=_candidate("sucrose", "cand_003"),
            ),
        ],
    )


def test_build_solve_document_structure() -> None:
    graph = _build_graph()
    doc = build_solve_document(graph)
    assert doc["schema_version"] == "1.0-draft"
    assert len(doc["ingredients"]) == 3
    assert doc["composition"]["source"] == "inline"
    assert "mass_balance" in {c["id"] for c in doc["constraints"]}


def test_declared_gram_values_require_nutrient_source_phrase() -> None:
    graph = MappedIngredientGraph(
        product_context=ProductContext(
            product_name="Macro Product",
            declared_values=[
                DeclaredValue(
                    value=3.0,
                    unit=UnitEnum.G,
                    basis=BasisEnum.PER_SERVING,
                    source_phrase="Total Fat 3g",
                ),
                DeclaredValue(
                    value=5.0,
                    unit=UnitEnum.G,
                    basis=BasisEnum.PER_SERVING,
                ),
            ],
        ),
        selections=[],
    )
    doc = build_solve_document(graph)
    assert [item["nutrient"] for item in doc["observations"]] == ["fat_g"]


def test_evaluate_runs_solver() -> None:
    graph = _build_graph()
    result = evaluate(graph)
    assert "fractions" in result or "node_fractions" in result
