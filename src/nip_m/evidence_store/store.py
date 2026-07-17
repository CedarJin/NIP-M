"""Evidence store implementations."""

from __future__ import annotations

import json
import os
import sqlite3
import threading
from abc import ABC, abstractmethod
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from nip_m.evidence_store.constants import ADJUDICATION_STATUSES, EVIDENCE_SCOPES
from nip_m.paths import EVIDENCE_STORE_DIR

_MEMORY_STORE: dict[str, dict[str, Any]] = {}
_MEMORY_PROMOTIONS: dict[str, dict[str, Any]] = {}
_INSTANCE: EvidenceStore | None = None
_LOCK = threading.Lock()


def _now() -> str:
    return datetime.now(UTC).isoformat()


class EvidenceStore(ABC):
    @abstractmethod
    def save_review(self, record: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def get_review_by_idempotency_key(self, key: str) -> dict[str, Any] | None:
        raise NotImplementedError

    @abstractmethod
    def get_review(self, review_id: str) -> dict[str, Any] | None:
        raise NotImplementedError

    @abstractmethod
    def update_adjudication(self, review_id: str, status: str) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def save_promotion(self, record: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError


class InMemoryEvidenceStore(EvidenceStore):
    def save_review(self, record: dict[str, Any]) -> dict[str, Any]:
        _MEMORY_STORE[record["idempotency_key"]] = record
        return record

    def get_review_by_idempotency_key(self, key: str) -> dict[str, Any] | None:
        return _MEMORY_STORE.get(key)

    def get_review(self, review_id: str) -> dict[str, Any] | None:
        for record in _MEMORY_STORE.values():
            if record["review_id"] == review_id:
                return record
        return None

    def update_adjudication(self, review_id: str, status: str) -> dict[str, Any]:
        record = self.get_review(review_id)
        if record is None:
            raise KeyError(review_id)
        if status not in ADJUDICATION_STATUSES:
            raise ValueError(f"Invalid adjudication status: {status}")
        updated = dict(record)
        updated["adjudication_status"] = status
        _MEMORY_STORE[record["idempotency_key"]] = updated
        return updated

    def save_promotion(self, record: dict[str, Any]) -> dict[str, Any]:
        _MEMORY_PROMOTIONS[record["promotion_id"]] = record
        return record


class SqliteEvidenceStore(EvidenceStore):
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS expert_reviews (
                    review_id TEXT PRIMARY KEY,
                    trace_id TEXT NOT NULL,
                    evidence_scope TEXT NOT NULL,
                    decision TEXT NOT NULL,
                    rationale TEXT NOT NULL,
                    reviewer TEXT NOT NULL,
                    adjudication_status TEXT NOT NULL DEFAULT 'pending',
                    reviewed_object TEXT NOT NULL DEFAULT '{}',
                    idempotency_key TEXT NOT NULL UNIQUE,
                    recorded_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS review_promotions (
                    promotion_id TEXT PRIMARY KEY,
                    review_id TEXT NOT NULL,
                    target_asset TEXT NOT NULL,
                    promotion_status TEXT NOT NULL DEFAULT 'queued',
                    promoted_payload TEXT NOT NULL DEFAULT '{}',
                    approved_by TEXT,
                    promoted_at TEXT,
                    notes TEXT
                );
                """
            )

    def save_review(self, record: dict[str, Any]) -> dict[str, Any]:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO expert_reviews (
                    review_id, trace_id, evidence_scope, decision, rationale,
                    reviewer, adjudication_status, reviewed_object,
                    idempotency_key, recorded_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record["review_id"],
                    record["trace_id"],
                    record["evidence_scope"],
                    record["decision"],
                    record["rationale"],
                    record["reviewer"],
                    record["adjudication_status"],
                    json.dumps(record.get("reviewed_object", {})),
                    record["idempotency_key"],
                    record["recorded_at"],
                ),
            )
        return record

    def get_review_by_idempotency_key(self, key: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM expert_reviews WHERE idempotency_key = ?",
                (key,),
            ).fetchone()
        return self._row_to_review(row) if row else None

    def get_review(self, review_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM expert_reviews WHERE review_id = ?",
                (review_id,),
            ).fetchone()
        return self._row_to_review(row) if row else None

    def update_adjudication(self, review_id: str, status: str) -> dict[str, Any]:
        if status not in ADJUDICATION_STATUSES:
            raise ValueError(f"Invalid adjudication status: {status}")
        with self._connect() as conn:
            conn.execute(
                "UPDATE expert_reviews SET adjudication_status = ? WHERE review_id = ?",
                (status, review_id),
            )
        record = self.get_review(review_id)
        if record is None:
            raise KeyError(review_id)
        return record

    def save_promotion(self, record: dict[str, Any]) -> dict[str, Any]:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO review_promotions (
                    promotion_id, review_id, target_asset, promotion_status,
                    promoted_payload, approved_by, promoted_at, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record["promotion_id"],
                    record["review_id"],
                    record["target_asset"],
                    record["promotion_status"],
                    json.dumps(record.get("promoted_payload", {})),
                    record.get("approved_by"),
                    record.get("promoted_at"),
                    record.get("notes"),
                ),
            )
        return record

    @staticmethod
    def _row_to_review(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "review_id": row["review_id"],
            "trace_id": row["trace_id"],
            "evidence_scope": row["evidence_scope"],
            "decision": row["decision"],
            "rationale": row["rationale"],
            "reviewer": row["reviewer"],
            "adjudication_status": row["adjudication_status"],
            "reviewed_object": json.loads(row["reviewed_object"]),
            "idempotency_key": row["idempotency_key"],
            "recorded_at": row["recorded_at"],
        }


def reset_memory_store() -> None:
    _MEMORY_STORE.clear()
    _MEMORY_PROMOTIONS.clear()


def configure_evidence_store(store: EvidenceStore | None) -> None:
    global _INSTANCE
    with _LOCK:
        _INSTANCE = store


def get_evidence_store() -> EvidenceStore:
    global _INSTANCE
    if _INSTANCE is not None:
        return _INSTANCE
    backend = os.environ.get("NIP_M_EVIDENCE_BACKEND", "memory")
    if backend == "sqlite":
        db_path = Path(
            os.environ.get("NIP_M_EVIDENCE_DB", EVIDENCE_STORE_DIR / "nip_m_evidence.db")
        )
        _INSTANCE = SqliteEvidenceStore(db_path)
    else:
        _INSTANCE = InMemoryEvidenceStore()
    return _INSTANCE


def validate_evidence_scope(scope: str) -> None:
    if scope not in EVIDENCE_SCOPES:
        raise ValueError(f"Unsupported evidence_scope: {scope}")


def new_review_id() -> str:
    return f"rev_{uuid4().hex[:12]}"
