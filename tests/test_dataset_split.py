"""Dataset split freeze tests."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
SPLITS_DIR = REPO_ROOT / "data" / "splits"
REF_CASES_DIR = REPO_ROOT / "examples" / "reference_cases"


def test_split_manifest_exists() -> None:
    assert (SPLITS_DIR / "manifest.json").exists()
    assert (SPLITS_DIR / "partitions.yaml").exists()


def test_split_hash_matches_manifest() -> None:
    manifest = json.loads((SPLITS_DIR / "manifest.json").read_text(encoding="utf-8"))
    split_hash = manifest.pop("split_hash")
    canonical = json.dumps(manifest, sort_keys=True, separators=(",", ":"))
    assert hashlib.sha256(canonical.encode("utf-8")).hexdigest() == split_hash


def test_all_reference_cases_assigned_once() -> None:
    manifest = json.loads((SPLITS_DIR / "manifest.json").read_text(encoding="utf-8"))
    partitions = manifest["dataset_partitions"]
    case_ids = sorted(p.stem for p in REF_CASES_DIR.glob("case_*.json"))
    assert partitions["reference_regression"]["case_ids"] == case_ids

    assigned: list[str] = []
    for name in ("development", "validation", "blind_test"):
        assigned.extend(partitions[name]["case_ids"])
    assert sorted(assigned) == case_ids
    assert len(assigned) == len(set(assigned))


def test_partitions_yaml_matches_manifest() -> None:
    manifest = json.loads((SPLITS_DIR / "manifest.json").read_text(encoding="utf-8"))
    yaml_doc = yaml.safe_load((SPLITS_DIR / "partitions.yaml").read_text(encoding="utf-8"))
    assert yaml_doc == manifest
