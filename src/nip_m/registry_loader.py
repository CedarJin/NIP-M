"""Load frozen registry artifacts."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

import yaml

from nip_m.paths import REPO_ROOT

REGISTRY_DIR = REPO_ROOT / "src" / "nip_m" / "registry"


@lru_cache(maxsize=1)
def load_rule_sets() -> dict[str, Any]:
    path = REGISTRY_DIR / "rule_sets.yaml"
    payload: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return payload


def rule_entry(rule_id: str) -> dict[str, Any] | None:
    entries = load_rule_sets().get("registry", {}).get("entries", [])
    for entry in entries:
        if entry.get("id") == rule_id:
            found: dict[str, Any] = entry
            return found
    return None
