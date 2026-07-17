# Failure modes report (v0.6.0)

**Scope:** Reference regression pipeline + known limitations before v1.0 statistical benchmark.

## Summary

| Category | Rate (reference cases) | Escalation |
|----------|------------------------|------------|
| Parser span mismatch | Low on flat labels; higher on deep nesting | T11 `parser_correction` |
| Semantic unresolved | Concepts without canonical mapping | T11 `semantic_mapping` |
| Search abstain | No FDC candidates | T11 after `SEARCH_NO_CANDIDATES` |
| Invalid proxy | Failed T6 validation | Remap via T5/T8 |
| Solver infeasible | B3 fortification / macro-only solver | T9 holds; T10 abstains → T11 |
| Budget exhausted | >100 combinations or oscillation | T11 `solver_recipe` |

## Parser (T2–T3)

**Symptoms:** `TREE_UNRESOLVED_FRAGMENT`, span mismatch vs gold.

**Mitigations:** Reference cases in `examples/reference_cases/`; expert corrections promoted to `reference_regression`.

**Not covered:** Bilingual labels beyond pilot cases; OCR noise.

## Mapper (T4–T8)

**Symptoms:** `SEARCH_NO_CANDIDATES`, low confidence below `abstain_threshold` (0.45).

**Mitigations:** Bridge seed (`evidence_store/bridge_seed.json`), food-form rules, B2 scoring weights.

**Known confusion:** Dry vs cooked states; taxonomy-neighbor records without bridge entry.

## Constraints (T9)

**Symptoms:** `CONSTRAINT_INTERPRETATION_AMBIGUOUS`, directional nutrients (e.g. vitamin D mcg) not passed to solver.

**Mitigations:** Three-layer intervals (rounding / regulatory / model slack); documented oat-milk walkthrough.

## Solver coupling (T10)

**Symptoms:** `SOLVER_INFEASIBLE`, `MAPPING_OSCILLATION_DETECTED`, `SOLVER_BUDGET_EXHAUSTED`.

**Mitigations:** Lazy expansion policy (`policies/solver_feedback.yaml`); max 100 combinations, 3 iterations.

**Limitation:** NuSol-T adapter uses energy/macros only; fortificant mcg constraints remain in T9.

## Expert loop (T11)

**Symptoms:** Duplicate review (handled idempotently), promotion without approval (rejected).

**Mitigations:** Six evidence scopes with promotion targets; full adjudication workflow (`submit_for_second_review` → `adjudicate_review` → `complete_promotion_workflow`).

## Evaluation gaps

- Statistical benchmark pilot structured (`data/benchmark/pilot/manifest.json`); **400-product gold set still pending**.
- Blind test requires `NIP_M_ALLOW_BLIND_TEST=1` and frozen `config_hash`.
- FDA validation report remains skeleton (`docs/US_FDA_RULESET_VALIDATION_REPORT.md`).

## Recommended monitoring

1. CI regression: `bash scripts/run_ci.sh`
2. Validation benchmark: `uv run python scripts/run_benchmark.py --partition validation`
3. Calibration: `uv run python scripts/calibrate_weights.py`
4. Config drift: compare `config_hash` in `data/config/frozen_b3_config.json`
5. Blind test (once): `NIP_M_ALLOW_BLIND_TEST=1 uv run python scripts/run_blind_test.py`
