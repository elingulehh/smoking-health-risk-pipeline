"""Ingest WHO GHO indicators into DuckDB.

    python -m ingestion.run                        # live API
    python -m ingestion.run --fixtures tests/fixtures   # offline, for CI
"""

from __future__ import annotations

import argparse
import json
import logging
import os
from pathlib import Path

from ingestion import gho
from ingestion.indicators import INDICATORS
from ingestion.load import connect, replace_countries, replace_indicator

log = logging.getLogger("ingestion")


def _fixture(dir_: Path, name: str) -> list[dict]:
    path = dir_ / f"{name}.json"
    return json.loads(path.read_text())["value"] if path.exists() else []


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--db", default=os.getenv("WAREHOUSE_PATH", "data/warehouse.duckdb"))
    parser.add_argument("--fixtures", type=Path, help="Load JSON fixtures instead of calling the API")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    con = connect(args.db)
    countries = _fixture(args.fixtures, "countries") if args.fixtures else gho.fetch_countries()
    replace_countries(con, countries)
    log.info("countries: %d", len(countries))

    any_changed = False
    for code in INDICATORS:
        records = _fixture(args.fixtures, code) if args.fixtures else gho.fetch_indicator(code)
        changed = replace_indicator(con, code, records)
        any_changed |= changed
        log.info("%-20s rows=%-6d changed=%s", code, len(records), changed)
    con.close()

    # Let GitHub Actions know whether downstream steps need to publish anything.
    if out := os.getenv("GITHUB_OUTPUT"):
        with open(out, "a") as fh:
            fh.write(f"data_changed={'true' if any_changed else 'false'}\n")
    log.info("done; data_changed=%s", any_changed)


if __name__ == "__main__":
    main()
