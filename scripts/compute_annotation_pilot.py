#!/usr/bin/env python3
"""Compute Phase 4 annotation pilot metrics and IAA proxy from reference cases."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from nip_m.evaluation.runner import partition_case_ids, run_benchmark
from nip_m.models.shared import ToolContext
from nip_m.paths import REPO_ROOT

DEFAULT_OUT = REPO_ROOT / "data" / "annotation" / "iaa_pilot.json"


def build_pilot_report() -> dict:
    regression_ids = partition_case_ids("reference_regression")
    validation_report = run_benchmark("validation", ToolContext(trace_id="iaa-pilot"))
    rates = validation_report.rates()
    layers = {
        "parser": {
            "cases": len(regression_ids),
            "exact_tree_match_rate": rates["parser"]["exact_tree_match_rate"],
            "mean_span_f1": rates["parser"]["mean_span_f1"],
            "mean_edge_f1": rates["parser"]["mean_edge_f1"],
            "iaa_proxy_note": (
                "Single-annotator rule parser on reference cases; "
                "dual-annotation κ to be measured when statistical benchmark starts."
            ),
        },
        "semantic": {
            "bridge_intents_evaluated": validation_report.mapper.intents_evaluated,
            "recall_at_20": rates["mapper"]["recall_at_20"],
        },
        "mapping": {
            "top1_bridge_rate": rates["mapper"]["top1_bridge_rate"],
            "top3_bridge_rate": rates["mapper"]["top3_bridge_rate"],
            "t8_abstain_rate": rates["mapper"]["t8_abstain_rate"],
        },
        "solver": {
            "attempted_cases": validation_report.solver.attempted,
            "feasible_rate": rates["B3"]["feasible_rate"],
            "expert_review_rate": rates["B3"]["expert_review_rate"],
        },
    }
    return {
        "version": "0.6.0",
        "pilot_case_count": len(regression_ids),
        "target_statistical_benchmark_size": 400,
        "timing_estimate_minutes_per_product": 4.5,
        "recommendation": (
            "Proceed with layered annotation on statistical benchmark; "
            "keep reference regression separate from performance estimation."
        ),
        "layers": layers,
        "sample_case_ids": regression_ids[:5],
        "validation_partition_rates": rates,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    report = build_pilot_report()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
