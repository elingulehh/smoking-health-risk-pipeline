"""Generate small, SYNTHETIC fixtures in the exact shape of the WHO GHO API.

Values are made up (loosely realistic) and exist only so tests and CI can run
the whole pipeline offline. Never use them for analysis.

    python tests/fixtures/make_fixtures.py
"""

import json
from pathlib import Path

HERE = Path(__file__).parent
COUNTRIES = [
    ("KEN", "Kenya", "AFR", "Africa"),
    ("UGA", "Uganda", "AFR", "Africa"),
    ("ZAF", "South Africa", "AFR", "Africa"),
    ("GBR", "United Kingdom of Great Britain and Northern Ireland", "EUR", "Europe"),
    ("IDN", "Indonesia", "SEAR", "South-East Asia"),
]
# base level per country for (smoking %, NCD 30-70 probability %, NCD rate, life expectancy)
BASE = {
    "KEN": (11.0, 22.0, 820, 61),
    "UGA": (12.0, 21.0, 760, 58),
    "ZAF": (24.0, 25.0, 900, 60),
    "GBR": (25.0, 12.0, 400, 78),
    "IDN": (36.0, 26.0, 950, 68),
}
SEXES = {"SEX_BTSX": 1.0, "SEX_MLE": 1.7, "SEX_FMLE": 0.3}
TOBACCO_YEARS = [2000, 2005, 2010, 2015, 2020, 2022, 2025, 2030]
OUTCOME_YEARS = list(range(2000, 2024))

_id = 1000


def fact(code, iso, region, region_name, year, sex, value, dim2=None, comment=None):
    global _id
    _id += 1
    low, high = round(value * 0.85, 1), round(value * 1.15, 1)
    return {
        "Id": _id, "IndicatorCode": code, "SpatialDimType": "COUNTRY", "SpatialDim": iso,
        "ParentLocationCode": region, "ParentLocation": region_name, "TimeDimType": "YEAR",
        "TimeDim": year, "Dim1Type": "SEX", "Dim1": sex,
        "Dim2Type": "AGEGROUP" if dim2 else None, "Dim2": dim2, "Dim3Type": None, "Dim3": None,
        "Value": f"{value} [{low}-{high}]", "NumericValue": value, "Low": low, "High": high,
        "Comments": comment, "Date": "2026-01-15T19:18:03.42+01:00",
        "TimeDimensionValue": str(year),
    }


def build():
    out = {}
    for code, share in [("M_Est_tob_curr_std", 1.15), ("M_Est_smk_curr_std", 1.0), ("M_Est_smk_daily_std", 0.8)]:
        rows = []
        for iso, _, reg, reg_name in COUNTRIES:
            for y in TOBACCO_YEARS:
                trend = 1 - 0.012 * (y - 2000)
                for sex, mult in SEXES.items():
                    v = round(BASE[iso][0] * share * trend * mult, 1)
                    note = "This is a projection." if y > 2022 else None
                    rows.append(fact(code, iso, reg, reg_name, y, sex, v, comment=note))
        out[code] = rows
    for code, idx, dim2 in [("NCDMORT3070", 1, "AGEGROUP_YEARS30-69"), ("WHS2_131", 2, None), ("WHOSIS_000001", 3, None)]:
        rows = []
        for iso, _, reg, reg_name in COUNTRIES:
            for y in OUTCOME_YEARS:
                drift = (1 + 0.004 * (y - 2000)) if idx == 3 else (1 - 0.006 * (y - 2000))
                for sex, mult in SEXES.items():
                    m = 1.0 if idx == 3 else (1.15 if sex == "SEX_MLE" else 0.85 if sex == "SEX_FMLE" else 1.0)
                    rows.append(fact(code, iso, reg, reg_name, y, sex, round(BASE[iso][idx] * drift * m, 1), dim2=dim2))
        out[code] = rows
    out["countries"] = [
        {"Code": iso, "Title": name, "Dimension": "COUNTRY", "ParentDimension": "REGION",
         "ParentCode": reg, "ParentTitle": reg_name}
        for iso, name, reg, reg_name in COUNTRIES
    ]
    for name, rows in out.items():
        (HERE / f"{name}.json").write_text(json.dumps({"value": rows}, indent=1))


if __name__ == "__main__":
    build()
