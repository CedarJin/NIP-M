"""Evidence store access layer."""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

import yaml

from nip_m.paths import EVIDENCE_STORE_DIR


def _load_yaml(name: str) -> dict[str, Any]:
    path = EVIDENCE_STORE_DIR / name
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


@lru_cache(maxsize=1)
def load_canonical_concepts() -> dict[str, dict[str, Any]]:
    data = _load_yaml("canonical_concepts.yaml")
    concepts: dict[str, dict[str, Any]] = data.get("concepts", {})
    return concepts


@lru_cache(maxsize=1)
def load_food_form_rules() -> list[dict[str, Any]]:
    data = _load_yaml("food_form_rules.yaml")
    rules: list[dict[str, Any]] = data.get("rules", [])
    return rules


@lru_cache(maxsize=1)
def load_bridge_seed() -> dict[str, Any]:
    path = EVIDENCE_STORE_DIR / "bridge_seed.json"
    payload: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return payload


def phrase_to_concept(text: str) -> str | None:
    lower = text.lower()
    best: tuple[int, str] | None = None
    for concept_id, spec in load_canonical_concepts().items():
        for phrase in spec.get("phrases", []):
            if phrase.lower() in lower:
                rank = len(phrase)
                if best is None or rank > best[0]:
                    best = (rank, concept_id)
    return best[1] if best else None


def bridge_entry(concept_id: str) -> dict[str, Any] | None:
    bridges: dict[str, Any] = load_bridge_seed().get("bridges", {})
    entry: dict[str, Any] | None = bridges.get(concept_id)
    return entry


def synonym_entries(concept_id: str) -> list[dict[str, Any]]:
    synonyms: dict[str, list[dict[str, Any]]] = load_bridge_seed().get("synonyms", {})
    return synonyms.get(concept_id, [])
