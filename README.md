# NIP-M — NuSol-T Ingredient Parser & Mapper

**Version:** v1.0-RC1  
**Protocol:** 0.6.0

NIP-M is a baseline-first, AI-optional framework for parsing U.S. packaged-food ingredient labels and mapping them to NuSol-T Solver-compatible nutrient proxies.

## Pipeline

```
Raw Label → ProductContext → IngredientTree → IngredientIntent
→ Grounded Candidates → MappedIngredientGraph → NuSol-T Solver
```

## Repository structure

See `docs/NIP-M项目实施计划书_v1.0-RC1_修订版.md` for the full implementation plan.

```text
src/nip_m/
├── registry/        # tools, schemas, error_codes, rule_sets (single source of truth)
├── models/          # Pydantic v2 models (editable source)
├── tools/           # T1–T11 baseline implementations
├── adapters/        # database, LLM, and solver adapters
├── policies/        # orchestration, caching, escalation configs
├── evidence_store/  # PostgreSQL schema + access layer
└── evaluation/      # benchmark runners
schemas/             # Generated JSON Schema exports (read-only)
examples/            # Reference regression cases and examples
tests/               # pytest suite
scripts/             # CI helpers and schema export
```

## Quick start

```bash
uv sync --dev
bash scripts/run_ci.sh
```

## Development

- Python 3.12+
- Pydantic v2
- ruff / mypy / pytest
- Registry-first governance: any tool name, error code, or rule ID referenced in code/docs must exist in `src/nip_m/registry/`.

## License

TBD — see `data/SOURCES.md` for data source licenses.
