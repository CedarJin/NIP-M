#!/usr/bin/env python3
"""Calibrate and freeze B0–B3 policy config on the validation split only."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

from nip_m.evaluation.runner import assert_calibration_partition, load_split_manifest, run_benchmark
from nip_m.models.shared import ToolContext
from nip_m.paths import POLICIES_DIR, REPO_ROOT

CONFIG_DIR = REPO_ROOT / "data" / "config"
DEFAULT_OUTPUT = CONFIG_DIR / "frozen_b3_config.json"


def _load_policy(name: str) -> dict[str, Any]:
    return yaml.safe_load((POLICIES_DIR / name).read_text(encoding="utf-8")) or {}


def _policy_hash(name: str) -> str:
    payload = (POLICIES_DIR / name).read_text(encoding="utf-8")
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _calibrate_abstain_threshold(
    *,
    base_threshold: float,
    top1_rate: float,
    recall_rate: float,
    abstain_rate: float | None,
    target_expert_rate: float,
) -> float:
    threshold = base_threshold
    if top1_rate >= 0.85 and recall_rate >= 0.90:
        threshold -= 0.03
    elif top1_rate < 0.70 or recall_rate < 0.80:
        threshold += 0.05
    if abstain_rate is not None and abstain_rate > target_expert_rate + 0.10:
        threshold -= 0.02
    elif abstain_rate is not None and abstain_rate < target_expert_rate - 0.10:
        threshold += 0.02
    return round(max(0.35, min(0.55, threshold)), 4)


def build_frozen_config(*, partition: str = "validation") -> dict[str, Any]:
    assert_calibration_partition(partition)

    report = run_benchmark(partition, ToolContext(trace_id="calibrate-weights"))
    rates = report.rates()
    manifest = load_split_manifest()
    mapping_weights = _load_policy("mapping_weights.yaml")
    solver_feedback = _load_policy("solver_feedback.yaml")
    orchestration = _load_policy("orchestration.yaml")
    baselines = _load_policy("baselines/b0_b2.yaml")

    mapper_rates = rates["mapper"]
    recall_rate = float(mapper_rates["recall_at_20"] or 0.0)
    top1_rate = float(mapper_rates["top1_bridge_rate"] or 0.0)
    t8_abstain_rate = mapper_rates["t8_abstain_rate"]
    target_expert_rate = float(
        orchestration.get("thresholds", {}).get("expert_review_rate_target", 0.40)
    )
    base_threshold = float(mapping_weights.get("abstain_threshold", 0.45))
    calibrated_threshold = _calibrate_abstain_threshold(
        base_threshold=base_threshold,
        top1_rate=top1_rate,
        recall_rate=recall_rate,
        abstain_rate=float(t8_abstain_rate) if t8_abstain_rate is not None else None,
        target_expert_rate=target_expert_rate,
    )

    frozen_mapping = dict(mapping_weights)
    frozen_mapping["weight_provenance"] = "validation_calibrated"
    frozen_mapping["abstain_threshold"] = calibrated_threshold
    frozen_mapping["validation_recall_at_20"] = recall_rate
    frozen_mapping["validation_top1_bridge_rate"] = top1_rate
    frozen_mapping["validation_t8_abstain_rate"] = t8_abstain_rate
    frozen_mapping["calibration_source_threshold"] = base_threshold

    config_body: dict[str, Any] = {
        "version": "0.6.0",
        "calibrated_on": partition,
        "split_hash": manifest["split_hash"],
        "weight_provenance": "validation_calibrated",
        "mapping_weights": frozen_mapping,
        "solver_feedback": solver_feedback,
        "orchestration": orchestration,
        "baselines": baselines,
        "validation_metrics": report.full_report(),
        "policy_hashes": {
            "mapping_weights.yaml": _policy_hash("mapping_weights.yaml"),
            "solver_feedback.yaml": _policy_hash("solver_feedback.yaml"),
            "orchestration.yaml": _policy_hash("orchestration.yaml"),
            "baselines/b0_b2.yaml": _policy_hash("baselines/b0_b2.yaml"),
        },
    }
    canonical = json.dumps(config_body, sort_keys=True, separators=(",", ":"))
    config_body["config_hash"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    config_body["calibrated_at"] = datetime.now(UTC).isoformat()
    return config_body


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--partition",
        default="validation",
        help="Split partition used for calibration (must be validation).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Path for frozen config JSON.",
    )
    args = parser.parse_args()
    config = build_frozen_config(partition=args.partition)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(config, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {args.output} (config_hash={config['config_hash'][:12]}...)")


if __name__ == "__main__":
    main()
