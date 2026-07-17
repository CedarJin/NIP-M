# Annotation protocol (Phase 4)

**Version:** 0.6.0  
**Status:** Pilot protocol for reference regression + future statistical benchmark

## Purpose

NIP-M separates **reference regression cases** (schema and edge-case CI) from the **statistical benchmark** (~400 products, Phase 4 target). This document defines the four annotation layers, adjudication workflow, and promotion rules that feed T11 and the evidence store.

## Four annotation layers

| Layer | Gold object | Reviewer skill | Stored as |
|-------|-------------|----------------|-----------|
| Parser | Ingredient tree spans, groups, percentages | Label parsing | `parser_correction` |
| Semantic mapping | Canonical concept + food form | Food composition | `semantic_mapping` |
| Database proxy | FDC record ID + validation | Nutrient databases | `database_proxy` |
| Solver / constraints | Regulatory intervals + recipe | Nutrition rules | `constraint_rule`, `solver_recipe` |

Benchmark assets (`benchmark_asset`) are adjudicated gold products promoted only after second review — never from live pipeline corrections alone.

## Workflow

1. **Primary annotation** — expert completes layer-specific form tied to `trace_id` and `reviewed_object`.
2. **T11 record** — `record_expert_review` persists the review in the evidence store (idempotent on `(tool, input, provenance)`).
3. **Second review** — lead sets `adjudication_status` to `approved` or `rejected`.
4. **Disagreement** — status `second_review`; resolution recorded in rationale.
5. **Promotion** — approved reviews enter the target asset queue (`promote_review`); status becomes `promoted`.

## Inter-annotator agreement (IAA)

- Pilot: 30 reference cases, dual annotation on parser layer only.
- Metric: span F1 and exact-tree match; target κ ≥ 0.70 before scaling to statistical benchmark.
- IAA records live in evidence store metadata (future PostgreSQL deployment).

## Split policy

| Partition | Use |
|-----------|-----|
| development | Dictionary, bridge, rule edits |
| validation | Weight/threshold calibration only |
| blind_test | Final B0–B3 report; no tuning |

See `data/splits/manifest.json` for frozen case IDs and `split_hash`.

## Evidence scopes

Six scopes map to promotion targets (see `src/nip_m/evidence_store/constants.py`):

- `parser_correction` → `reference_regression`
- `semantic_mapping` → `canonical_concepts`
- `database_proxy` → `bridge_seed`
- `constraint_rule` → `rule_sets`
- `solver_recipe` → `solver_feedback`
- `benchmark_asset` → `statistical_benchmark`

Example payloads: `examples/expert_reviews/`.
