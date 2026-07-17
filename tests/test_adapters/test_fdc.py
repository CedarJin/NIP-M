"""FDC adapter contract tests."""

from __future__ import annotations

import pytest

from nip_m.adapters.databases.fdc import get_fdc_adapter
from nip_m.evidence_store.loader import load_bridge_seed


@pytest.fixture(scope="module")
def adapter():
    return get_fdc_adapter()


def test_list_releases(adapter) -> None:
    releases = adapter.list_releases()
    assert len(releases) >= 2
    assert all("release_id" in item for item in releases)


def test_get_database_metadata(adapter) -> None:
    metadata = adapter.get_database_metadata()
    assert metadata["database"] == "fdc"
    assert metadata["record_count"] > 0


def test_get_record_and_nutrients(adapter) -> None:
    bridge = next(iter(load_bridge_seed()["bridges"].values()))
    record = adapter.get_record(bridge["record_id"], bridge["release"])
    assert record is not None
    assert record["description"]
    nutrients = adapter.get_nutrients(bridge["record_id"], bridge["release"])
    assert isinstance(nutrients, dict)


def test_validate_record(adapter) -> None:
    bridge = next(iter(load_bridge_seed()["bridges"].values()))
    result = adapter.validate_record(bridge["record_id"], bridge["release"])
    assert result["valid"] is True
    assert result["snapshot_hash"] == bridge["snapshot_hash"]


def test_search_returns_ranked_candidates(adapter) -> None:
    hits = adapter.search("oats rolled", top_k=5)
    assert hits
    assert all("score" in item for item in hits)
    assert hits[0]["score"] >= hits[-1]["score"]
