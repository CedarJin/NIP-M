#!/usr/bin/env python3
"""Freeze dataset partitions and emit an immutable split hash."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
REF_CASES_DIR = REPO_ROOT / "examples" / "reference_cases"
SPLITS_DIR = REPO_ROOT / "data" / "splits"


def load_reference_case_ids() -> list[str]:
    return sorted(p.stem for p in REF_CASES_DIR.glob("case_*.json"))


def stratify(case_ids: list[str]) -> dict[str, list[str]]:
    """Assign reference cases to dev/val/blind buckets by stable hash."""
    buckets = {"development": [], "validation": [], "blind_test": []}
    for case_id in case_ids:
        digest = int(hashlib.sha256(case_id.encode()).hexdigest(), 16)
        bucket = ["development", "validation", "blind_test"][digest % 3]
        buckets[bucket].append(case_id)
    for bucket in buckets:
        buckets[bucket].sort()
    return buckets


def main() -> None:
    SPLITS_DIR.mkdir(parents=True, exist_ok=True)
    case_ids = load_reference_case_ids()
    stratified = stratify(case_ids)

    partitions = {
        "dataset_partitions": {
            "reference_regression": {
                "purpose": "schema_and_edge_case_regression",
                "target_size": "30-50",
                "usable_for_development": True,
                "case_ids": case_ids,
            },
            "development": {
                "purpose": "dictionary_rules_bridge_and_prompt_development",
                "target_fraction": 0.50,
                "case_ids": stratified["development"],
            },
            "validation": {
                "purpose": "weights_thresholds_routing_and_calibration",
                "target_fraction": 0.25,
                "case_ids": stratified["validation"],
            },
            "blind_test": {
                "purpose": "final_B0_B3_and_A1_A4_reporting",
                "target_fraction": 0.25,
                "access_policy": "frozen_blind_until_final",
                "case_ids": stratified["blind_test"],
            },
        },
        "metadata": {
            "frozen_at": datetime.now(UTC).isoformat(),
            "reference_case_count": len(case_ids),
            "statistical_benchmark_status": "pending",
            "note": (
                "Reference regression cases are partitioned for parser development only. "
                "Statistical benchmark products will be added in Phase 4 without changing "
                "these case IDs."
            ),
        },
    }

    canonical = json.dumps(partitions, sort_keys=True, separators=(",", ":"))
    split_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    partitions["split_hash"] = split_hash

    (SPLITS_DIR / "partitions.yaml").write_text(
        yaml.safe_dump(partitions, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )
    (SPLITS_DIR / "manifest.json").write_text(
        json.dumps(partitions, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Frozen split for {len(case_ids)} reference cases")
    print(f"split_hash={split_hash}")


if __name__ == "__main__":
    main()
