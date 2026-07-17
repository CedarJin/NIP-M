"""Benchmark runner and frozen config tests."""

from __future__ import annotations

import hashlib
import json

import pytest

from nip_m.evaluation.runner import (
    assert_calibration_partition,
    load_split_manifest,
    partition_case_ids,
    run_benchmark,
)
from nip_m.paths import REPO_ROOT
from scripts.calibrate_weights import build_frozen_config

CONFIG_PATH = REPO_ROOT / "data" / "config" / "frozen_b3_config.json"


def test_validation_partition_has_cases() -> None:
    case_ids = partition_case_ids("validation")
    assert len(case_ids) >= 5


def test_run_benchmark_validation_includes_b3_rates() -> None:
    report = run_benchmark("validation")
    rates = report.rates()
    assert report.partition == "validation"
    assert report.parser.cases == len(report.case_ids)
    assert "B3" in rates
    assert rates["mapper"]["recall_at_20"] is not None
    assert "baselines" in rates


def test_calibration_partition_guard() -> None:
    with pytest.raises(ValueError, match="validation"):
        assert_calibration_partition("blind_test")


def test_frozen_config_hash_stable() -> None:
    assert CONFIG_PATH.exists()
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    body = dict(config)
    stored_hash = body.pop("config_hash")
    body.pop("calibrated_at", None)
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":"))
    assert hashlib.sha256(canonical.encode("utf-8")).hexdigest() == stored_hash
    assert config["calibrated_on"] == "validation"
    assert config["weight_provenance"] == "validation_calibrated"
    assert config["split_hash"] == load_split_manifest()["split_hash"]
    assert "validation_metrics" in config
    assert "rates" in config["validation_metrics"]


def test_build_frozen_config_matches_file() -> None:
    built = build_frozen_config(partition="validation")
    stored = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    assert built["config_hash"] == stored["config_hash"]
