# NuSol-T Solver Adapter Contract

**Adapter:** `src/nip_m/adapters/solvers/nusol_t/adapter.py`  
**NuSol-T API:** `nusol.solve(yaml_path: str) -> dict[str, Any]`  
**Contract version:** 0.6.0

## Scope

This adapter converts a `MappedIngredientGraph` into a NuSol-T `SolveDocument` (YAML) and invokes the solver. It is a Phase 0 stub: real nutrient profiles must come from validated database records in later phases.

## Mapping rules

### Ingredients

- Each `SelectedCandidate` with a non-null `candidate` becomes one NuSol-T ingredient.
- Ingredient `id` is derived from the candidate description (lowercase, underscores, alphanumeric, max 64 chars).
- `declaration_position` is the order in the selection list.
- `declaration_group` is `main` in Phase 0 (role-aware grouping is v1.1).

### Composition matrix

- Phase 0 uses a hard-coded seed table keyed by `IngredientIntent.canonical_concept`.
- Nutrients: `energy_kcal`, `protein_g`, `fat_g`, `carbohydrate_g`.
- Missing concepts produce zero rows; the solver may then report infeasibility.
- v1.0 must replace this with FDC-backed profiles validated by T6.

### Observations

- Only numeric `DeclaredValue`s with unit `kcal` or `g` are mapped.
- A ±5% interval is added around the declared value as a soft observation.
- v1.0 must map nutrients using the canonical nutrient registry and separate rounding / tolerance / slack intervals.

### Constraints

- Hard `mass_balance`: ingredient fractions sum to 1.
- Soft `nutrient_interval`: observations are matched with weight 10.
- v1.0 must add ingredient-order constraints, percentage constraints, and regulatory tolerance intervals from T9.

### Missing nutrients

- The adapter does **not** fill missing nutrient values with zero.
- If a selected candidate has no known composition profile, the row is omitted or left empty, and the run may fail infeasible.

## Error handling

- If `nusol` is not installed, the smoke test skips.
- If the solver reports infeasible, the adapter raises `RuntimeError` with the solver diagnostics.

## Smoke test

See `tests/test_adapters/test_nusol_t.py`.
