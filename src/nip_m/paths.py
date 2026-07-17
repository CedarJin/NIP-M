"""Repository path helpers."""

from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SNAPSHOT_DIR = REPO_ROOT / "data" / "snapshots"
EVIDENCE_STORE_DIR = REPO_ROOT / "evidence_store"
POLICIES_DIR = REPO_ROOT / "policies"
SPLITS_DIR = REPO_ROOT / "data" / "splits"
