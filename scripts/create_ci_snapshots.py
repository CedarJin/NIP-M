#!/usr/bin/env python3
"""Create small deterministic FDC parquet snapshots for CI.

The full FDC snapshots are intentionally gitignored. CI needs enough frozen records to
exercise the adapter, mapper, and solver tests without downloading large datasets.
"""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import polars as pl

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SNAPSHOT_DIR = REPO_ROOT / "data" / "snapshots"
BRIDGE_SEED_PATH = REPO_ROOT / "evidence_store" / "bridge_seed.json"

OUTPUT_FILES = {
    "Foundation": "fdc_foundation.parquet",
    "SR Legacy": "fdc_sr_legacy.parquet",
}


def _macro_profile(concept_id: str, description: str) -> dict[str, float]:
    text = f"{concept_id} {description}".lower()
    if any(term in text for term in ("water", "salt", "chloride", "vitamin", "mineral")):
        return {"1008": 0.0, "1003": 0.0, "1004": 0.0, "1005": 0.0}
    if "oil" in text or "butter" in text:
        return {"1008": 884.0, "1003": 0.0, "1004": 100.0, "1005": 0.0}
    if any(term in text for term in ("sugar", "sucrose", "honey", "syrup", "molasses")):
        return {"1008": 387.0, "1003": 0.0, "1004": 0.0, "1005": 100.0}
    if any(term in text for term in ("flour", "oat", "rice", "grain", "bread", "pasta", "starch")):
        return {"1008": 360.0, "1003": 10.0, "1004": 3.0, "1005": 72.0}
    if any(term in text for term in ("nut", "seed", "peanut", "almond", "walnut", "cashew")):
        return {"1008": 580.0, "1003": 18.0, "1004": 50.0, "1005": 22.0}
    if any(term in text for term in ("milk", "cream", "cheese", "yogurt")):
        return {"1008": 70.0, "1003": 3.5, "1004": 3.5, "1005": 5.0}
    if any(
        term in text for term in ("beef", "chicken", "pork", "turkey", "salmon", "tuna", "shrimp")
    ):
        return {"1008": 180.0, "1003": 22.0, "1004": 9.0, "1005": 0.0}
    if any(
        term in text
        for term in ("apple", "banana", "orange", "berry", "carrot", "tomato", "spinach")
    ):
        return {"1008": 55.0, "1003": 1.0, "1004": 0.2, "1005": 12.0}
    return {"1008": 100.0, "1003": 2.0, "1004": 1.0, "1005": 20.0}


def _row(concept_id: str, bridge: dict[str, Any]) -> dict[str, Any]:
    nutrients = [
        {"nutrient_id": nutrient_id, "amount": amount}
        for nutrient_id, amount in sorted(_macro_profile(concept_id, bridge["description"]).items())
    ]
    return {
        "fdc_id": str(bridge["record_id"]),
        "description": bridge["description"],
        "data_type": bridge["data_type"],
        "nutrients": nutrients,
        "record_snapshot_hash": bridge["snapshot_hash"],
    }


def create_snapshots(snapshot_dir: Path, *, force: bool = False) -> list[dict[str, Any]]:
    seed = json.loads(BRIDGE_SEED_PATH.read_text(encoding="utf-8"))
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    entries: list[dict[str, Any]] = []

    rows_by_type: dict[str, list[dict[str, Any]]] = {data_type: [] for data_type in OUTPUT_FILES}
    for concept_id, bridge in seed["bridges"].items():
        data_type = bridge["data_type"]
        if data_type not in rows_by_type:
            continue
        rows_by_type[data_type].append(_row(concept_id, bridge))

    for data_type, rows in rows_by_type.items():
        output_path = snapshot_dir / OUTPUT_FILES[data_type]
        if output_path.exists() and not force:
            entries.append({"data_type": data_type, "file": str(output_path), "record_count": None})
            continue
        pl.DataFrame(rows).write_parquet(output_path)
        entries.append(
            {"data_type": data_type, "file": str(output_path), "record_count": len(rows)}
        )

    manifest = {
        "generated_at": datetime.now(UTC).isoformat(),
        "source": "ci_bridge_seed_fixture",
        "entries": entries,
    }
    (snapshot_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return entries


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot-dir", type=Path, default=DEFAULT_SNAPSHOT_DIR)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    entries = create_snapshots(args.snapshot_dir, force=args.force)
    print(json.dumps(entries, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
