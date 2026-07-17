# Acceptance thresholds

**Version:** Phase 0 temporary thresholds  
**Status:** Owner sign-off pending

These thresholds are intentionally temporary and will be refined after the Phase 0 annotation pilot and validation-set calibration.

## Contract and regression acceptance

| Metric | Target |
|--------|--------|
| Schema validation rate | 100% |
| Raw-span invariants | 100% |
| Registry lint | 100% |
| Invalid database ID rate | 0 |
| Solver budget/oscillation detection | 100% effective |
| Uncontrolled loop rate | 0 |
| Trace completeness | ≥ 99% |

## Parser statistical metrics (development/validation set)

| Metric | Phase 0 target |
|--------|----------------|
| Ingredient span F1 | ≥ 85% |
| Parent-child edge F1 | ≥ 70% |
| Group assignment accuracy | ≥ 85% |
| Explicit percentage extraction accuracy | ≥ 90% |

## Mapper metrics (validation set)

| Metric | Phase 0 target |
|--------|----------------|
| Top-1 accuracy | ≥ 60% |
| Top-3 accuracy | ≥ 75% |
| Recall@20 | ≥ 85% |
| Invalid ID rate | 0 |

## B3 Solver-coupled metrics

| Metric | Phase 0 target |
|--------|----------------|
| Initial Top-1 feasible rate | ≥ 50% |
| Lazy expansion feasible rate | ≥ 60% |
| Average combinations tested | ≤ 20 |
| Expert-review rate | ≤ 40% |

## Efficiency and cost

| Metric | Phase 0 target |
|--------|----------------|
| Wall-clock latency/product | ≤ 2 s |
| Database queries/product | ≤ 10 |
| Solver runs/product | ≤ 5 |
