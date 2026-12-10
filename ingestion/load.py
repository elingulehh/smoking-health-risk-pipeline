"""Write raw API records into the DuckDB warehouse's raw schema."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb

RAW_DDL = """
create schema if not exists raw;

create table if not exists raw.gho_facts (
    indicator_code varchar not null,
    fact_id bigint not null,
    payload json not null,
    _loaded_at timestamp not null,
    primary key (indicator_code, fact_id)
);

create table if not exists raw.gho_countries (
    code varchar primary key,
    payload json not null,
    _loaded_at timestamp not null
);

create table if not exists raw.ingestion_log (
    run_at timestamp not null,
    indicator_code varchar not null,
    row_count integer not null,
    content_hash varchar not null,
    changed boolean not null
);
"""


def connect(db_path: str | Path) -> duckdb.DuckDBPyConnection:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db_path))
    con.execute(RAW_DDL)
    return con


def content_hash(records: list[dict[str, Any]]) -> str:
    """Stable hash of the measured values, ignoring ids and timestamps that change on republish."""
    keys = ("SpatialDim", "TimeDim", "Dim1", "Dim2", "Dim3", "NumericValue", "Low", "High")
    canon = sorted(json.dumps([r.get(k) for k in keys], default=str) for r in records)
    return hashlib.sha256("\n".join(canon).encode()).hexdigest()


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def replace_indicator(con: duckdb.DuckDBPyConnection, code: str, records: list[dict[str, Any]]) -> bool:
    """Swap in the latest snapshot of one indicator atomically. Returns True if the data changed.

    WHO revises past estimates when new surveys land, so each run replaces the whole
    indicator instead of appending. The content hash lets the scheduler skip commits
    when nothing moved.
    """
    if not records:
        raise ValueError(f"API returned no records for {code}; refusing to wipe existing data")

    new_hash = content_hash(records)
    prev = con.execute(
        "select content_hash from raw.ingestion_log where indicator_code = ? order by run_at desc limit 1",
        [code],
    ).fetchone()
    changed = prev is None or prev[0] != new_hash
    loaded_at = _now()

    con.execute("begin transaction")
    try:
        con.execute("delete from raw.gho_facts where indicator_code = ?", [code])
        con.executemany(
            "insert into raw.gho_facts values (?, ?, ?, ?)",
            [(code, r["Id"], json.dumps(r), loaded_at) for r in records],
        )
        con.execute(
            "insert into raw.ingestion_log values (?, ?, ?, ?, ?)",
            [loaded_at, code, len(records), new_hash, changed],
        )
        con.execute("commit")
    except Exception:
        con.execute("rollback")
        raise
    return changed


def replace_countries(con: duckdb.DuckDBPyConnection, records: list[dict[str, Any]]) -> None:
    if not records:
        raise ValueError("API returned no countries")
    loaded_at = _now()
    con.execute("begin transaction")
    con.execute("delete from raw.gho_countries")
    con.executemany(
        "insert into raw.gho_countries values (?, ?, ?)",
        [(r["Code"], json.dumps(r), loaded_at) for r in records],
    )
    con.execute("commit")
