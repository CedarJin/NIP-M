# Data snapshots

Generated: 2026-07-17T23:26:55.586718+00:00

| Source | Release ID | Record count | SHA-256 | Download date | File |
|--------|-----------|--------------|---------|---------------|------|
| foundation | FDC_Foundation_2024-10-31 | 68875 | `0f8bdfeb8166274e8fc0eebebde79fd34c184d0152517d91ef3f2c8559e0c81e` | 2026-07-17 | `data/snapshots/fdc_foundation.parquet` |
| sr_legacy | FDC_SR_Legacy_2018-04 | 7793 | `89584a3cad1c9f50fd092edf160a64aa6c8323ef2b7e71f6a48187461efe1d4e` | 2026-07-17 | `data/snapshots/fdc_sr_legacy.parquet` |
| off_taxonomy | OFF_taxonomy_2026-07-17 | 6477 | `1b378fe06c03a254f4dda2cf51ef64acb6d7ec8a75a36a110cd92a6a1b6c42b9` | 2026-07-17 | `data/snapshots/off_ingredients_taxonomy.json` |
| off_products_sample | OFF_products_sample_2026-07-17 | 10000 | `db1c7a288d04704d7c65f6f483f84fd5a86120f11847ee43793e36ef1b86bd0e` | 2026-07-17 | `data/snapshots/off_products_sample.parquet` |

## Snapshot policy

- Each record carries a `record_snapshot_hash` in FDC parquet tables.
- Large snapshot files live under `data/snapshots/` and are gitignored.
- Re-run `python scripts/download_snapshots.py` to refresh metadata.
