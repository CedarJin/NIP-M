# Annotation pilot report (Phase 4)

**Version:** 0.6.0  
**Pilot size:** 30 reference regression cases  
**Statistical benchmark target:** 400 products  

## Summary

Phase 4 pilot used the frozen reference regression set to validate annotation protocol structure and estimate expert workload. These cases remain **CI regression only** and are not a statistical performance estimate.

Machine-readable output: `data/annotation/iaa_pilot.json` (regenerate with `uv run python scripts/compute_annotation_pilot.py`).

## Layer readiness

| Layer | Pilot signal | Next step |
|-------|--------------|-----------|
| Parser | Exact-tree and span checks on 30 cases | Dual annotation κ on statistical benchmark |
| Semantic | Bridge-linked intent recall on validation split | Expert semantic gold for benchmark products |
| Mapping | Top-1/Top-3 bridge proxy on validation split | Mapping gold with rejection reasons |
| Solver | B3 feasible/abstain rates on solvable cases | Solver gold recipes for benchmark subset |

## Timing estimate

Budget **4.5 minutes/product** for primary parser annotation (Phase 0 assumption). Re-estimate after first 50 statistical benchmark products.

## IAA policy

- Pilot IAA proxy uses single rule-parser pass on reference cases.
- Target κ ≥ 0.70 on parser layer before scaling annotation to 400 products.
- Adjudication records flow through T11 → evidence store → promotion (see `docs/annotation_protocol.md`).

## Benchmark structure

- Pilot manifest: `data/benchmark/pilot/manifest.json`
- Status: `data/benchmark/status.json` (`pilot_structured`)
- Frozen config: `data/config/frozen_b3_config.json`
