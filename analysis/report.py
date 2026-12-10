"""Write REPORT.md: the headline findings, regenerated automatically on every data refresh."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

import duckdb

FOCUS = "KEN"


def build_report(marts: Path, focus: str = FOCUS) -> str:
    con = duckdb.connect()
    for p in marts.glob("*.parquet"):
        con.execute(f"create view {p.stem} as select * from read_parquet('{p}')")

    profile = con.sql("select * from mart_country_risk_profile").df()
    if profile.empty:
        return "# Smoking health risk report\n\nNo data yet.\n"
    year = int(profile["year"].iloc[0])
    top = profile.sort_values("risk_rank").head(10)

    progress = con.sql("select * from mart_tobacco_target_progress").df()
    n_on_track = int(progress["on_track"].sum())

    corr = con.sql(
        "select * from mart_exposure_outcome_correlation where lag_years = 10 "
        "order by outcome_year desc limit 1"
    ).df()

    focus_row = profile[profile["country_code"] == focus]
    focus_trend = con.sql(
        f"""select year, smoking_pct, ncd_premature_death_pct
            from mart_country_year_risk
            where country_code = '{focus}' and year in (2000, 2010, {year})
            order by year"""
    ).df()

    lines = [
        "# Smoking health risk report",
        "",
        f"_Generated automatically on {date.today():%d %B %Y} from WHO Global Health Observatory data._",
        "",
        "## Headlines",
        "",
        f"- **{len(profile)} countries** profiled for {year}, the latest year with observed (not projected) data.",
        f"- **{n_on_track} of {len(progress)} countries** are on track for the WHO target of a 30% relative "
        "cut in tobacco use between 2010 and 2025 (2025 values are WHO projections).",
    ]
    if not corr.empty:
        r = corr.iloc[0]
        lines.append(
            f"- Across {int(r.n_countries)} countries, smoking prevalence in {int(r.outcome_year) - 10} correlates "
            f"with premature NCD mortality in {int(r.outcome_year)} at **r = {r.pearson_r:.2f}** "
            "(ecological, not causal)."
        )
    if not focus_row.empty:
        f = focus_row.iloc[0]
        lines.append(
            f"- **{f.country_name}** ranks {int(f.risk_rank)} of {len(profile)} on the composite risk score "
            f"(tier: {f.risk_tier})."
        )

    focus_name = focus_row.iloc[0].country_name if not focus_row.empty else focus
    focus_trend["year"] = focus_trend["year"].astype(str)
    lines += ["", f"## {focus_name} over time", "", focus_trend.to_markdown(index=False, floatfmt=".1f")]
    regions = con.sql(
        """select region_name as region, countries, avg_smoking_pct, avg_ncd_premature_death_pct,
                  smoking_ncd_correlation as r, critical_risk_countries as critical,
                  countries_on_track || ' of ' || countries_with_target_data as on_track_2025
           from mart_region_summary order by region_name"""
    ).df() if (marts / "mart_region_summary.parquet").exists() else None
    if regions is not None:
        lines += ["", "## By WHO region", "", regions.to_markdown(index=False, floatfmt=".2f")]

    lines += [
        "",
        "## Highest composite risk",
        "",
        top[["risk_rank", "country_name", "smoking_pct", "ncd_premature_death_pct", "risk_tier"]]
        .to_markdown(index=False, floatfmt=".1f"),
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--marts", type=Path, default=Path("data/marts"))
    parser.add_argument("--out", type=Path, default=Path("REPORT.md"))
    args = parser.parse_args()
    args.out.write_text(build_report(args.marts))
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
