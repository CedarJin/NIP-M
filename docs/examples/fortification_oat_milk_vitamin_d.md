# Fortification Walkthrough: Oat Milk Vitamin D

This document records the Phase 3 closed-loop walkthrough for a fortified oat beverage label.

## Label excerpt

```text
INGREDIENTS: WATER, OATS, SUNFLOWER OIL, SALT.
VITAMINS AND MINERALS: VITAMIN D, CALCIUM CARBONATE.
```

Declared panel:

- Energy: 45 kcal per serving
- Vitamin D: 2.5 mcg per serving

## Pipeline stages

1. **T2** parses a `vitamins_and_minerals` group containing `VITAMIN D` and `CALCIUM CARBONATE`.
2. **T4** maps fortificant nodes to `vitamin_d` and `calcium_carbonate` canonical concepts with fortificant state profiles.
3. **T7** classifies both nodes as `fortificant` with directional nutrient policies.
4. **T9** emits three separated layers for the energy declaration:
   - `rounding` via `US_FDA_ROUNDING_ENERGY_V1`
   - directional `regulatory_tolerance` Class I for vitamin D (`at_least`)
   - independent `model_slack`
5. **T9** also emits:
   - `percentage` constraints for any grouped low-amount declarations when present
   - `directional_nutrient` constraints for fortificant nodes
6. **T10** evaluates the mapped graph with NuSol-T using FDC-backed composition profiles and lazy expansion under `policies/solver_feedback.yaml`.

## Expected Phase 3 outcomes

- Constraint layers remain separate; no unified ±20% tolerance band.
- Fortificant nodes receive directional Class I semantics rather than being treated as placeholders.
- Solver coupling produces a point solution or abstains with budget/oscillation diagnostics.

## Regression anchor

Automated coverage lives in:

- `tests/test_resolve_label_constraints.py`
- `tests/test_phase3_pipeline.py::test_oat_milk_fortification_case`

## Open v1.1 follow-ups

- Potency/carrier premix model for vitamin D dose reconstruction
- Explicit transformation model for hydrated oats vs dry oat proxy
