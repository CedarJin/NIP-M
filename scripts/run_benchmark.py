#!/usr/bin/env python3
"""Run B0–B3 benchmark metrics on a frozen dataset partition."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from nip_m.evaluation.runner import run_benchmark, write_report
from nip_m.models.shared import ToolContext
from nip_m.paths import REPO_ROOT

DEFAULT_OUT = REPO_ROOT / "data" / "benchmark_reports"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--partition",
        default="validation",
        choices=["development", "validation", "blind_test", "reference_regression"],
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional JSON report path (default: data/benchmark_reports/<partition>.json).",
    )
    args = parser.parse_args()
    report = run_benchmark(args.partition, ToolContext(trace_id=f"benchmark-{args.partition}"))
    out = args.output or (DEFAULT_OUT / f"{args.partition}.json")
    write_report(report, out)
    print(json.dumps(report.to_dict(), indent=2))


if __name__ == "__main__":
    main()
