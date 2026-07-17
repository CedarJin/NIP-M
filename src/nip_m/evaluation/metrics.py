"""Evaluation metric helpers for benchmark reporting."""

from __future__ import annotations

from typing import Any


def _span_set(spans: list[dict[str, Any]]) -> set[tuple[int, int]]:
    return {(int(s["start"]), int(s["end"])) for s in spans}


def span_f1(
    expected: list[dict[str, Any]] | None,
    actual: list[dict[str, Any]] | None,
) -> float | None:
    if not expected:
        return None
    exp = _span_set(expected)
    act = _span_set(actual or [])
    if not exp and not act:
        return 1.0
    tp = len(exp & act)
    if tp == 0:
        return 0.0
    precision = tp / len(act) if act else 0.0
    recall = tp / len(exp)
    if precision + recall == 0:
        return 0.0
    return 2 * precision * recall / (precision + recall)


def edge_f1(
    expected: list[dict[str, Any]] | None,
    actual: list[dict[str, Any]] | None,
) -> float | None:
    if not expected:
        return None

    def _edge_set(edges: list[dict[str, Any]]) -> set[tuple[str, str]]:
        out: set[tuple[str, str]] = set()
        for edge in edges:
            parent = edge["parent"]
            for child in edge.get("children", []):
                out.add((parent, child))
        return out

    exp = _edge_set(expected)
    act = _edge_set(actual or [])
    if not exp and not act:
        return 1.0
    tp = len(exp & act)
    if tp == 0:
        return 0.0
    precision = tp / len(act) if act else 0.0
    recall = tp / len(exp)
    if precision + recall == 0:
        return 0.0
    return 2 * precision * recall / (precision + recall)


def rate(numerator: int, denominator: int) -> float | None:
    if denominator == 0:
        return None
    return round(numerator / denominator, 4)
