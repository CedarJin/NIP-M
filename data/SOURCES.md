# Data sources

## FDC (USDA FoodData Central)

- **Full name:** USDA FoodData Central
- **URL:** https://fdc.nal.usda.gov/
- **API:** https://api.nal.usda.gov/fdc/v1/
- **License:** Public domain (U.S. Government work)
- **Planned use:** Foundation + SR Legacy + Branded nutrient profiles as candidate sources.
- **Status:** Foundation + SR Legacy parquet snapshots downloaded via `scripts/download_snapshots.py` (release IDs in `data/SNAPSHOT.md`).

## Open Food Facts (OFF)

- **Full name:** Open Food Facts
- **URL:** https://world.openfoodfacts.org/
- **Data URL:** https://world.openfoodfacts.org/data
- **License:** Open Database License (ODbL)
- **Planned use:** Taxonomy compatibility, synonym expansion, weak-supervised evidence.
- **Status:** Ingredients taxonomy JSON + capped product sample parquet via `scripts/download_snapshots.py`.

- **Full name:** Nutrition Coordinating Center Food & Nutrient Database
- **URL:** https://www.ncc.umn.edu/
- **License:** Commercial license required
- **Planned use:** Optional candidate source for research-grade profiles.
- **Status:** Not downloaded in Phase 0.

## Reference regression cases

- **Source:** Synthetic examples authored for NIP-M Phase 0.
- **License:** Project internal
- **Use:** Schema, span, and parser regression tests only. Not for performance benchmarking.

## NuSol-T

- **Source:** Sibling repository `../NuSol-T`
- **License:** TBD
- **Use:** Solver integration and smoke tests.
