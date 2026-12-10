"""Export mart tables to Parquet so the dashboard runs without the warehouse file."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import duckdb

MARTS = [
    "dim_country",
    "mart_country_year_risk",
    "mart_tobacco_target_progress",
    "mart_country_risk_profile",
    "mart_exposure_outcome_correlation",
    "mart_region_summary",
]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default=os.getenv("WAREHOUSE_PATH", "data/warehouse.duckdb"))
    parser.add_argument("--out", default="data/marts")
    args = parser.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(args.db, read_only=True)
    for table in MARTS:
        path = out / f"{table}.parquet"
        con.execute(f"copy (select * from marts.{table} order by all) to '{path}' (format parquet)")
        print(f"marts.{table} -> {path}")
    con.close()


if __name__ == "__main__":
    main()
