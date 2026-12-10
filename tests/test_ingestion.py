import json
from pathlib import Path

import pytest

from ingestion import gho
from ingestion.load import connect, content_hash, replace_indicator

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def records():
    return json.loads((FIXTURES / "M_Est_smk_curr_std.json").read_text())["value"]


@pytest.fixture
def con(tmp_path):
    return connect(tmp_path / "wh.duckdb")


def count(con, code="M_Est_smk_curr_std"):
    return con.execute("select count(*) from raw.gho_facts where indicator_code = ?", [code]).fetchone()[0]


def test_first_load_is_a_change(con, records):
    assert replace_indicator(con, "M_Est_smk_curr_std", records) is True
    assert count(con) == len(records)


def test_reload_same_values_is_not_a_change_and_does_not_duplicate(con, records):
    replace_indicator(con, "M_Est_smk_curr_std", records)
    # WHO re-publishes with new ids but identical values: no change, no duplicates
    republished = [{**r, "Id": r["Id"] + 10_000, "Date": "2027-01-01"} for r in records]
    assert replace_indicator(con, "M_Est_smk_curr_std", republished) is False
    assert count(con) == len(records)


def test_revised_estimate_is_detected(con, records):
    replace_indicator(con, "M_Est_smk_curr_std", records)
    revised = [dict(r) for r in records]
    revised[0]["NumericValue"] += 0.5
    assert replace_indicator(con, "M_Est_smk_curr_std", revised) is True


def test_empty_response_never_wipes_existing_data(con, records):
    replace_indicator(con, "M_Est_smk_curr_std", records)
    with pytest.raises(ValueError):
        replace_indicator(con, "M_Est_smk_curr_std", [])
    assert count(con) == len(records)


def test_content_hash_ignores_record_order(records):
    assert content_hash(records) == content_hash(list(reversed(records)))


def test_paginate_follows_next_link(monkeypatch):
    pages = {
        "first": {"value": [{"Id": 1}], "@odata.nextLink": "second"},
        "second": {"value": [{"Id": 2}]},
    }
    monkeypatch.setattr(gho, "_get", lambda url, params=None: pages[url])
    assert [r["Id"] for r in gho._paginate("first")] == [1, 2]
