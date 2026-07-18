# NIP-M API (v0.6.0)

**Status:** Pre-v1.0 reference implementation  
**Registry:** `src/nip_m/registry/tools.yaml` is the source of truth.

## Tool invocation pattern

Every tool exposes a `contract.py` with:

```python
def run(input: Input, ctx: ToolContext) -> ToolResult:
    ...
```

- **Input / Output** — Pydantic models; JSON schemas exported under `schemas/`.
- **ToolContext** — `trace_id`, optional `provenance` (impl/model/db/ruleset versions).
- **ToolResult** — `status` (`success` | `partial` | `abstain` | `error`), `output`, `errors`, `idempotency_key`.

Idempotency: T1–T10 are side-effect free and cacheable. **T11** has side effects; duplicate submissions with the same idempotency key return the original record.

## Tools T1–T11

| Tool | Name | Side effects |
|------|------|--------------|
| T1 | `normalize_product_context` | No |
| T2 | `parse_ingredient_label` | No |
| T3 | `validate_ingredient_tree` | No |
| T4 | `interpret_ingredient` | No |
| T5 | `search_food_database` | No |
| T6 | `validate_food_record` | No |
| T7 | `classify_ingredient_role` | No |
| T8 | `select_nutrient_proxy` | No |
| T9 | `resolve_label_constraints` | No |
| T10 | `evaluate_mapping_with_solver` | No |
| T11 | `record_expert_review` | **Yes** |

## Evidence store

Backend selection via environment:

| Variable | Values | Default |
|----------|--------|---------|
| `NIP_M_EVIDENCE_BACKEND` | `memory`, `sqlite` | `memory` |
| `NIP_M_EVIDENCE_DB` | path | `evidence_store/nip_m_evidence.db` |

Python API:

```python
from nip_m.evidence_store import get_evidence_store, promote_review

store = get_evidence_store()
review = store.get_review("rev_...")
promotion = promote_review("rev_...", approved_by="lead@example.com")
```

PostgreSQL schema: `evidence_store/schema.sql` is a deployment-target schema artifact; the current runtime implementation supports only `memory` and `sqlite` backends.

## Policies

Loaded from `policies/` via `nip_m.policies_loader`:

- `mapping_weights.yaml` — mapper scoring weights
- `solver_feedback.yaml` — B3 lazy expansion and budget
- `orchestration.yaml` — abstain → T11 routing thresholds
- `baselines/b0_b2.yaml` — B0–B3 feature definitions

Frozen calibration output: `data/config/frozen_b3_config.json` (`config_hash` covers all policy blobs + validation metrics).

## Evaluation

```bash
uv run python scripts/run_benchmark.py --partition validation
uv run python scripts/calibrate_weights.py
uv run python scripts/compute_annotation_pilot.py
NIP_M_ALLOW_BLIND_TEST=1 uv run python scripts/run_blind_test.py
```

Use `NIP_M_USE_FROZEN_CONFIG=1` to apply calibrated weights from `data/config/frozen_b3_config.json` in T8.

Module: `nip_m.evaluation.runner.run_benchmark(partition)` returns parser, mapper, B0–B2 baseline, and B3 solver rates.

## Error codes

Registered in `src/nip_m/registry/error_codes.yaml`. Tools return structured `ToolError` with `code`, `message`, and optional `detail`.

## Baselines B0–B3

| Profile | Features |
|---------|----------|
| B0 | name |
| B1 | name, taxonomy |
| B2 | name, taxonomy, state, nutrient_prior |
| B3 | B2 + solver feedback |

Structure frozen in Phase 3; weights calibrated on validation split in Phase 4.
