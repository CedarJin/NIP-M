"""Blind test access policy tests."""

from __future__ import annotations

import pytest

from nip_m.evaluation.runner import assert_blind_test_access, assert_calibration_partition


def test_calibration_partition_guard() -> None:
    with pytest.raises(ValueError, match="validation"):
        assert_calibration_partition("blind_test")


def test_blind_test_requires_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("NIP_M_ALLOW_BLIND_TEST", raising=False)
    with pytest.raises(PermissionError):
        assert_blind_test_access()


def test_blind_test_allowed_with_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("NIP_M_ALLOW_BLIND_TEST", "1")
    assert_blind_test_access()  # should not raise
