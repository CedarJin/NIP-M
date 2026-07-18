"""Frozen B0–B2 baseline scoring structure for mapper ablations."""

from __future__ import annotations

from typing import Any

from nip_m.policies_loader import load_baseline_configs, load_mapping_weights


def enabled_features(profile: str) -> set[str]:
    configs = load_baseline_configs().get("baselines", {})
    spec = configs.get(profile, configs.get("B2", {}))
    return set(spec.get("features", []))


def score_components(
    *,
    profile: str,
    name: float,
    taxonomy: float,
    state: float,
    nutrient_prior: float,
    record_quality: float,
    weights: dict[str, float] | None = None,
) -> tuple[float, dict[str, float]]:
    effective_weights = weights or load_mapping_weights().get("weights", {})
    features = enabled_features(profile)
    components = {
        "name": name if "name" in features else 0.0,
        "taxonomy": taxonomy if "taxonomy" in features else 0.0,
        "state": state if "state" in features else 0.0,
        "nutrient_prior": nutrient_prior if "nutrient_prior" in features else 0.0,
        "record_quality": record_quality if "record_quality" in features else 0.0,
    }
    total = sum(effective_weights.get(key, 0.0) * value for key, value in components.items())
    return total, components


def baseline_metadata() -> dict[str, Any]:
    return load_baseline_configs()
