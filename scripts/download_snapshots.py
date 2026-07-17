#!/usr/bin/env python3
"""Download FDC and OFF snapshots and convert them to Parquet under data/snapshots/."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from urllib.request import urlretrieve

import polars as pl

REPO_ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT_DIR = REPO_ROOT / "data" / "snapshots"
RAW_DIR = SNAPSHOT_DIR / "raw"

FDC_RELEASES = {
    "foundation": {
        "release_id": "FDC_Foundation_2024-10-31",
        "url": "https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_foundation_food_csv_2024-10-31.zip",
        "food_csv": "food.csv",
        "nutrient_csv": "food_nutrient.csv",
        "data_type": "Foundation",
    },
    "sr_legacy": {
        "release_id": "FDC_SR_Legacy_2018-04",
        "url": "https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_sr_legacy_food_csv_2018-04.zip",
        "food_csv": "food.csv",
        "nutrient_csv": "food_nutrient.csv",
        "data_type": "SR Legacy",
    },
}

OFF_TAXONOMY_URL = "https://static.openfoodfacts.org/data/taxonomies/ingredients.json"
OFF_SAMPLE_URL = "https://static.openfoodfacts.org/data/en.openfoodfacts.org.products.csv.gz"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {url} -> {dest}")
    urlretrieve(url, dest)


def extract_zip(zip_path: Path, dest_dir: Path) -> Path:
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(dest_dir)
    return dest_dir


def _record_snapshot_hash(
    record_id: str,
    description: str,
    data_type: str,
    nutrients: dict[str, float],
) -> str:
    payload = json.dumps(
        {
            "record_id": record_id,
            "description": description,
            "data_type": data_type,
            "nutrients": nutrients,
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    return sha256_text(payload)


def convert_fdc_release(name: str, cfg: dict, raw_dir: Path, out_dir: Path) -> dict:
    zip_path = raw_dir / f"{name}.zip"
    if not zip_path.exists():
        download(cfg["url"], zip_path)

    extract_dir = raw_dir / name
    if not extract_dir.exists():
        extract_dir.mkdir(parents=True, exist_ok=True)
        extract_zip(zip_path, extract_dir)

    food_path = next(extract_dir.rglob(cfg["food_csv"]))
    nutrient_path = next(extract_dir.rglob(cfg["nutrient_csv"]))

    foods = pl.read_csv(food_path, infer_schema_length=10_000, ignore_errors=True)
    nutrients = pl.read_csv(nutrient_path, infer_schema_length=10_000, ignore_errors=True)

    desc_col = "description" if "description" in foods.columns else "food_description"
    id_col = "fdc_id" if "fdc_id" in foods.columns else "id"

    foods = foods.select(
        pl.col(id_col).cast(pl.Utf8).alias("fdc_id"),
        pl.col(desc_col).cast(pl.Utf8).alias("description"),
        pl.lit(cfg["data_type"]).alias("data_type"),
    )

    nutrient_cols = nutrients.columns
    amount_col = "amount" if "amount" in nutrient_cols else "value"
    nutrient_id_col = "nutrient_id" if "nutrient_id" in nutrient_cols else "nutrientid"
    food_id_col = "fdc_id" if "fdc_id" in nutrient_cols else "food_id"

    nutrient_agg = (
        nutrients.select(
            pl.col(food_id_col).cast(pl.Utf8).alias("fdc_id"),
            pl.col(nutrient_id_col).cast(pl.Utf8).alias("nutrient_id"),
            pl.col(amount_col).cast(pl.Float64, strict=False).alias("amount"),
        )
        .group_by("fdc_id")
        .agg(pl.struct(["nutrient_id", "amount"]).sort_by("nutrient_id").alias("nutrients"))
    )

    merged = foods.join(nutrient_agg, on="fdc_id", how="left").with_columns(
        pl.struct(["fdc_id", "description", "data_type", "nutrients"])
        .map_elements(
            lambda row: _record_snapshot_hash(
                row["fdc_id"],
                row["description"] or "",
                row["data_type"],
                {
                    str(item["nutrient_id"]): float(item["amount"])
                    for item in (row["nutrients"] or [])
                    if item["amount"] is not None
                },
            ),
            return_dtype=pl.Utf8,
        )
        .alias("record_snapshot_hash")
    )

    out_path = out_dir / f"fdc_{name}.parquet"
    merged.write_parquet(out_path)
    return {
        "source": name,
        "release_id": cfg["release_id"],
        "data_type": cfg["data_type"],
        "record_count": merged.height,
        "file": str(out_path.relative_to(REPO_ROOT)),
        "sha256": sha256_file(out_path),
        "download_date": datetime.now(UTC).date().isoformat(),
    }


def download_off_taxonomy(raw_dir: Path, out_dir: Path) -> dict:
    dest = raw_dir / "off_ingredients_taxonomy.json"
    if not dest.exists():
        download(OFF_TAXONOMY_URL, dest)
    out_path = out_dir / "off_ingredients_taxonomy.json"
    shutil.copy2(dest, out_path)
    return {
        "source": "off_taxonomy",
        "release_id": f"OFF_taxonomy_{datetime.now(UTC).date().isoformat()}",
        "record_count": len(json.loads(out_path.read_text(encoding="utf-8"))),
        "file": str(out_path.relative_to(REPO_ROOT)),
        "sha256": sha256_file(out_path),
        "download_date": datetime.now(UTC).date().isoformat(),
    }


def download_off_sample(raw_dir: Path, out_dir: Path, max_rows: int) -> dict:
    """Download a capped OFF product sample for Phase 0 local development."""
    gz_path = raw_dir / "off_products.csv.gz"
    if not gz_path.exists():
        download(OFF_SAMPLE_URL, gz_path)

    df = pl.read_csv(
        gz_path,
        separator="\t",
        infer_schema_length=5_000,
        ignore_errors=True,
        truncate_ragged_lines=True,
        n_rows=max_rows,
    )
    keep = [
        c
        for c in [
            "code",
            "product_name",
            "ingredients_text",
            "ingredients_tags",
            "categories_tags",
            "nutriments",
            "last_modified_t",
        ]
        if c in df.columns
    ]
    sample = df.select(keep)
    out_path = out_dir / "off_products_sample.parquet"
    sample.write_parquet(out_path)
    return {
        "source": "off_products_sample",
        "release_id": f"OFF_products_sample_{datetime.now(UTC).date().isoformat()}",
        "record_count": sample.height,
        "file": str(out_path.relative_to(REPO_ROOT)),
        "sha256": sha256_file(out_path),
        "download_date": datetime.now(UTC).date().isoformat(),
        "note": f"First {max_rows} rows of OFF CSV export; not a statistical benchmark.",
    }


def write_snapshot_md(entries: list[dict]) -> None:
    lines = [
        "# Data snapshots",
        "",
        f"Generated: {datetime.now(UTC).isoformat()}",
        "",
        "| Source | Release ID | Record count | SHA-256 | Download date | File |",
        "|--------|-----------|--------------|---------|---------------|------|",
    ]
    for entry in entries:
        lines.append(
            "| {source} | {release_id} | {record_count} | `{sha256}` | {download_date} | `{file}` |".format(
                **entry
            )
        )
    lines.extend(
        [
            "",
            "## Snapshot policy",
            "",
            "- Each record carries a `record_snapshot_hash` in FDC parquet tables.",
            "- Large snapshot files live under `data/snapshots/` and are gitignored.",
            "- Re-run `python scripts/download_snapshots.py` to refresh metadata.",
            "",
        ]
    )
    manifest_path = SNAPSHOT_DIR / "manifest.json"
    manifest_path.write_text(json.dumps(entries, indent=2), encoding="utf-8")
    (REPO_ROOT / "data" / "SNAPSHOT.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--off-max-rows",
        type=int,
        default=50_000,
        help="Maximum OFF product rows to retain in the Phase 0 sample parquet.",
    )
    parser.add_argument(
        "--skip-off-products",
        action="store_true",
        help="Skip OFF product CSV download (taxonomy only).",
    )
    args = parser.parse_args()

    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    entries: list[dict] = []

    for name, cfg in FDC_RELEASES.items():
        entries.append(convert_fdc_release(name, cfg, RAW_DIR, SNAPSHOT_DIR))

    entries.append(download_off_taxonomy(RAW_DIR, SNAPSHOT_DIR))
    if not args.skip_off_products:
        entries.append(download_off_sample(RAW_DIR, SNAPSHOT_DIR, args.off_max_rows))

    write_snapshot_md(entries)
    print(f"Wrote {len(entries)} snapshot entries to data/SNAPSHOT.md")


if __name__ == "__main__":
    main()
