"""Load orchestration and mapping policies from policies/."""

from __future__ import annotations

import json
import os
from functools import lru_cache
from typing import Any, cast

import yaml

from nip_m.paths import POLICIES_DIR, REPO_ROOT

FROZEN_CONFIG_PATH = REPO_ROOT / "data" / "config" / "frozen_b3_config.json"


def _load(name: str) -> dict[str, Any]:
    path = POLICIES_DIR / name
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


@lru_cache(maxsize=1)
def load_mapping_weights() -> dict[str, Any]:
    return _load("mapping_weights.yaml")


@lru_cache(maxsize=1)
def load_candidate_source_policy() -> dict[str, Any]:
    return _load("candidate_source.yaml")


@lru_cache(maxsize=1)
def load_baseline_configs() -> dict[str, Any]:
    return _load("baselines/b0_b2.yaml")


@lru_cache(maxsize=1)
def load_solver_feedback() -> dict[str, Any]:
    return _load("solver_feedback.yaml")


@lru_cache(maxsize=1)
def load_orchestration() -> dict[str, Any]:
    return _load("orchestration.yaml")


@lru_cache(maxsize=1)
def load_frozen_config() -> dict[str, Any]:
    if not FROZEN_CONFIG_PATH.exists():
        raise FileNotFoundError(f"Missing frozen config: {FROZEN_CONFIG_PATH}")
    return cast(dict[str, Any], json.loads(FROZEN_CONFIG_PATH.read_text(encoding="utf-8")))


def effective_mapping_weights() -> dict[str, Any]:
    if os.environ.get("NIP_M_USE_FROZEN_CONFIG") == "1":
        return cast(dict[str, Any], load_frozen_config()["mapping_weights"])
    return load_mapping_weights()
