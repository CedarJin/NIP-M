"""Evidence store constants."""

from __future__ import annotations

EVIDENCE_SCOPES = (
    "parser_correction",
    "semantic_mapping",
    "database_proxy",
    "constraint_rule",
    "solver_recipe",
    "benchmark_asset",
)

ADJUDICATION_STATUSES = (
    "pending",
    "second_review",
    "approved",
    "rejected",
    "promoted",
)

PROMOTION_TARGETS = {
    "parser_correction": "reference_regression",
    "semantic_mapping": "canonical_concepts",
    "database_proxy": "bridge_seed",
    "constraint_rule": "rule_sets",
    "solver_recipe": "solver_feedback",
    "benchmark_asset": "statistical_benchmark",
}
