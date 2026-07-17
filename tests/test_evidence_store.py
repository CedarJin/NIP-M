"""SQLite evidence store tests."""

from __future__ import annotations

from nip_m.evidence_store.store import SqliteEvidenceStore


def test_sqlite_store_roundtrip(tmp_path) -> None:
    store = SqliteEvidenceStore(tmp_path / "test.db")
    record = {
        "review_id": "rev_test001",
        "trace_id": "trace-1",
        "decision": "accept",
        "rationale": "test",
        "evidence_scope": "parser_correction",
        "reviewer": "test@local",
        "adjudication_status": "pending",
        "reviewed_object": {"node_id": "ing_1"},
        "recorded_at": "2026-07-17T00:00:00+00:00",
        "idempotency_key": "key-001",
    }
    store.save_review(record)
    assert store.get_review("rev_test001") == record
    assert store.get_review_by_idempotency_key("key-001") == record
    updated = store.update_adjudication("rev_test001", "approved")
    assert updated["adjudication_status"] == "approved"
