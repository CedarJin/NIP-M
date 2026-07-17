#!/usr/bin/env python3
"""Run final blind-test benchmark (B0–B3) with access guard."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from nip_m.evaluation.runner import assert_blind_test_access, run_benchmark
from nip_m.models.shared import ToolContext
from nip_m.paths import REPO_ROOT
from nip_m.policies_loader import load_frozen_config

DEFAULT_OUT = REPO_ROOT / "data" / "benchmark_reports" / "blind_test.json"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUT,
        help="JSON report path.",
    )
    args = parser.parse_args()

    assert_blind_test_access()
    frozen = load_frozen_config()
    report = run_benchmark("blind_test", ToolContext(trace_id="blind-test-final"))
    payload = report.full_report()
    payload["frozen_config_hash"] = frozen["config_hash"]
    payload["note"] = (
        "Blind test report generated with frozen config. "
        "Do not tune policies based on these results."
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(payload["rates"], indent=2))
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
