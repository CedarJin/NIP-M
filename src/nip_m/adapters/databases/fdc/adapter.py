"""USDA FoodData Central database adapter."""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Any

import duckdb

from nip_m.paths import SNAPSHOT_DIR

RELEASES = [
    {
        "release_id": "FDC_Foundation_2024-10-31",
        "database": "fdc",
        "data_type": "Foundation",
        "parquet": "fdc_foundation.parquet",
    },
    {
        "release_id": "FDC_SR_Legacy_2018-04",
        "database": "fdc",
        "data_type": "SR Legacy",
        "parquet": "fdc_sr_legacy.parquet",
    },
]

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


def _lexical_score(query: str, description: str) -> float:
    query_tokens = _tokenize(query)
    if not query_tokens:
        return 0.0
    desc_tokens = set(_tokenize(description))
    overlap = sum(1 for token in query_tokens if token in desc_tokens)
    base = overlap / len(query_tokens)
    length_penalty = min(len(description) / 120.0, 1.0) * 0.15
    branded_penalty = 0.25 if re.search(r"[A-Z]{5,}", description) else 0.0
    return max(base - length_penalty - branded_penalty, 0.0)


class FdcAdapter:
    """Adapter over local FDC parquet snapshots."""

    def __init__(self, snapshot_dir: Any | None = None) -> None:
        self.snapshot_dir = snapshot_dir or SNAPSHOT_DIR
        self._conn: duckdb.DuckDBPyConnection | None = None

    @property
    def conn(self) -> duckdb.DuckDBPyConnection:
        if self._conn is None:
            conn = duckdb.connect()
            parts: list[str] = []
            for release in RELEASES:
                path = self.snapshot_dir / release["parquet"]
                if not path.exists():
                    continue
                parts.append(
                    "SELECT *, '{release_id}' AS release FROM read_parquet('{path}')".format(
                        release_id=release["release_id"],
                        path=str(path),
                    )
                )
            if not parts:
                conn.close()
                raise FileNotFoundError(
                    f"No FDC parquet snapshots found under {self.snapshot_dir}. "
                    "Run scripts/download_snapshots.py first."
                )
            conn.execute("CREATE OR REPLACE VIEW fdc_foods AS " + " UNION ALL BY NAME ".join(parts))
            self._conn = conn
        return self._conn

    def list_releases(self) -> list[dict[str, Any]]:
        return [
            {
                "release_id": release["release_id"],
                "database": release["database"],
                "data_type": release["data_type"],
                "parquet": str(self.snapshot_dir / release["parquet"]),
            }
            for release in RELEASES
            if (self.snapshot_dir / release["parquet"]).exists()
        ]

    def get_database_metadata(self) -> dict[str, Any]:
        count_row = self.conn.execute("SELECT COUNT(*) FROM fdc_foods").fetchone()
        count = count_row[0] if count_row is not None else 0
        return {
            "database": "fdc",
            "record_count": count,
            "releases": self.list_releases(),
            "snapshot_dir": str(self.snapshot_dir),
        }

    def get_record(self, record_id: str, release: str | None = None) -> dict[str, Any] | None:
        query = "SELECT * FROM fdc_foods WHERE fdc_id = ?"
        params: list[Any] = [str(record_id)]
        if release:
            query += " AND release = ?"
            params.append(release)
        row = self.conn.execute(query, params).fetchone()
        if row is None:
            return None
        columns = [desc[0] for desc in self.conn.description or []]
        return dict(zip(columns, row, strict=False))

    def get_nutrients(self, record_id: str, release: str | None = None) -> dict[str, float]:
        record = self.get_record(record_id, release)
        if record is None:
            return {}
        nutrients = record.get("nutrients") or []
        parsed: dict[str, float] = {}
        for item in nutrients:
            if item is None:
                continue
            nutrient_id = item.get("nutrient_id") if isinstance(item, dict) else item[0]
            amount = item.get("amount") if isinstance(item, dict) else item[1]
            if nutrient_id is not None and amount is not None:
                parsed[str(nutrient_id)] = float(amount)
        return parsed

    def validate_record(self, record_id: str, release: str | None = None) -> dict[str, Any]:
        record = self.get_record(record_id, release)
        if record is None:
            return {"valid": False, "reason": "record_not_found"}
        if not record.get("record_snapshot_hash"):
            return {"valid": False, "reason": "missing_snapshot_hash"}
        if record.get("data_type") not in {"Foundation", "SR Legacy", "Survey_FNDDS"}:
            return {"valid": False, "reason": "data_type_not_allowed"}
        return {
            "valid": True,
            "record_id": record["fdc_id"],
            "description": record["description"],
            "data_type": record["data_type"],
            "snapshot_hash": record["record_snapshot_hash"],
            "release": record["release"],
        }

    def search(
        self,
        query: str,
        *,
        filters: dict[str, Any] | None = None,
        top_k: int = 20,
    ) -> list[dict[str, Any]]:
        filters = filters or {}
        allowed_types = filters.get(
            "data_types",
            ["Foundation", "SR Legacy"],
        )
        tokens = _tokenize(query)
        primary = tokens[0] if tokens else query.lower()
        placeholders = ", ".join("?" for _ in allowed_types)
        sql = f"""
            SELECT fdc_id, description, data_type, record_snapshot_hash, release, nutrients
            FROM fdc_foods
            WHERE data_type IN ({placeholders})
              AND lower(description) LIKE ?
            LIMIT 500
        """
        like = f"%{primary}%"
        rows = self.conn.execute(sql, [*allowed_types, like]).fetchall()
        columns = [desc[0] for desc in self.conn.description or []]
        scored: list[tuple[float, dict[str, Any]]] = []
        for row in rows:
            record = dict(zip(columns, row, strict=False))
            score = _lexical_score(query, record["description"])
            if score <= 0:
                continue
            record["score"] = score
            scored.append((score, record))
        scored.sort(key=lambda item: (-item[0], len(item[1]["description"])))
        return [item[1] for item in scored[:top_k]]


@lru_cache(maxsize=1)
def get_fdc_adapter() -> FdcAdapter:
    return FdcAdapter()
