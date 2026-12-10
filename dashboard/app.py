"""Streamlit dashboard over the exported mart Parquet files: `streamlit run dashboard/app.py`."""

from pathlib import Path

import altair as alt
import duckdb
import pandas as pd
import streamlit as st

MARTS = Path(__file__).resolve().parent.parent / "data" / "marts"

st.set_page_config(page_title="Smoking Health Risk Analysis", page_icon="🚭", layout="wide")


@st.cache_data(ttl=3600)
def load(table: str) -> pd.DataFrame:
    path = MARTS / f"{table}.parquet"
    if not path.exists():
        return pd.DataFrame()
    return duckdb.sql(f"select * from read_parquet('{path}')").df()


risk = load("mart_country_year_risk")
profile = load("mart_country_risk_profile")
progress = load("mart_tobacco_target_progress")
corr = load("mart_exposure_outcome_correlation")
regions = load("mart_region_summary")

st.title("🚭 Smoking Health Risk Analysis")
st.caption(
    "WHO Global Health Observatory data, refreshed automatically by a scheduled pipeline "
    "(Python, DuckDB, dbt, GitHub Actions). Correlations are between countries, not individuals, "
    "and do not prove causation."
)

if risk.empty:
    st.warning("No data yet. Run `make pipeline` to ingest and build the marts.")
    st.stop()

countries = sorted(risk["country_name"].unique())
default = [c for c in ["Kenya", "Uganda", "United Republic of Tanzania", "South Africa"] if c in countries]
selected = st.multiselect("Countries", countries, default=default or countries[:3])
year = int(profile["year"].iloc[0]) if not profile.empty else int(risk["year"].max())

# KPI row for the first selected country
if selected:
    focus = profile[profile["country_name"] == selected[0]]
    if not focus.empty:
        f = focus.iloc[0]
        c1, c2, c3, c4 = st.columns(4)
        c1.metric(f"Smoking prevalence, {year}", f"{f.smoking_pct:.1f}%")
        c2.metric("Men vs women", f"{f.male_smoking_pct:.1f}% / {f.female_smoking_pct:.1f}%")
        c3.metric("Premature NCD death risk", f"{f.ncd_premature_death_pct:.1f}%")
        c4.metric("Composite risk rank", f"{int(f.risk_rank)} of {len(profile)}", help="1 = highest risk")
        st.caption(f"{f.country_name}, {year}. Risk tier: **{f.risk_tier}**.")

view = risk[risk["country_name"].isin(selected)].assign(
    estimate=lambda d: d["has_projected_values"].map({True: "WHO projection", False: "WHO estimate"})
)
left, right = st.columns(2)
with left:
    st.subheader("Smoking prevalence over time (%)")
    st.altair_chart(
        alt.Chart(view).mark_line().encode(
            x=alt.X("year:O", title=None),
            y=alt.Y("smoking_pct:Q", title="% of adults 15+"),
            color=alt.Color("country_name:N", title=None, legend=alt.Legend(labelLimit=260)),
            strokeDash=alt.StrokeDash(
                "estimate:N", title=None, sort=["WHO estimate", "WHO projection"]
            ),
            tooltip=["country_name", "year", "smoking_pct", "male_smoking_pct", "female_smoking_pct"],
        ),
        width="stretch",
    )
with right:
    st.subheader("Probability of dying 30-70 from NCDs (%)")
    st.altair_chart(
        alt.Chart(view.dropna(subset=["ncd_premature_death_pct"])).mark_line().encode(
            x=alt.X("year:O", title=None),
            y=alt.Y("ncd_premature_death_pct:Q", title="%"),
            color=alt.Color("country_name:N", title=None, legend=alt.Legend(labelLimit=260)),
            tooltip=["country_name", "year", "ncd_premature_death_pct"],
        ),
        width="stretch",
    )

st.subheader(f"Smoking vs premature NCD mortality across countries, {year}")
scatter = profile.assign(highlight=profile["country_name"].isin(selected))
st.altair_chart(
    alt.Chart(scatter).mark_circle(size=80).encode(
        x=alt.X("smoking_pct:Q", title="Smoking prevalence (%)"),
        y=alt.Y("ncd_premature_death_pct:Q", title="Probability of dying 30-70 from NCDs (%)"),
        color=alt.Color("risk_tier:N", title="Risk tier", legend=alt.Legend(labelLimit=300, orient="bottom", columns=2)),
        opacity=alt.condition("datum.highlight", alt.value(1.0), alt.value(0.35)),
        tooltip=["country_name", "smoking_pct", "ncd_premature_death_pct", "risk_tier", "risk_rank"],
    ).properties(height=440),
    width="stretch",
)
if not corr.empty:
    lag = corr[corr["lag_years"] == 10].sort_values("outcome_year").tail(1)
    if not lag.empty:
        r = lag.iloc[0]
        st.caption(
            f"Smoking in {int(r.outcome_year) - 10} vs NCD mortality in {int(r.outcome_year)}: "
            f"r = {r.pearson_r:.2f}, R² = {r.r_squared:.2f}, n = {int(r.n_countries)} countries."
        )

left, right = st.columns(2)
with left:
    st.subheader("WHO 2025 target: 30% cut in tobacco use since 2010")
    n = int(progress["on_track"].sum())
    st.write(f"**{n} of {len(progress)}** countries on track (2025 values are WHO projections).")
    st.dataframe(
        progress.sort_values("relative_reduction_pct", ascending=False)[
            ["country_name", "baseline_pct", "target_year_pct", "relative_reduction_pct", "on_track"]
        ].rename(columns={"country_name": "Country", "baseline_pct": "2010 %", "target_year_pct": "2025 %",
                          "relative_reduction_pct": "Cut %", "on_track": "On track"}),
        hide_index=True,
        width="stretch",
    )
with right:
    st.subheader("Highest composite risk")
    st.dataframe(
        profile.sort_values("risk_rank")[
            ["risk_rank", "country_name", "smoking_pct", "ncd_premature_death_pct", "risk_tier"]
        ].rename(columns={"risk_rank": "Rank", "country_name": "Country", "smoking_pct": "Smoking %",
                          "ncd_premature_death_pct": "NCD death risk %", "risk_tier": "Tier"}),
        hide_index=True,
        width="stretch",
    )

if not regions.empty:
    st.subheader("By WHO region")
    st.dataframe(
        regions[["region_name", "countries", "avg_smoking_pct", "avg_male_smoking_pct", "avg_female_smoking_pct",
                 "avg_ncd_premature_death_pct", "smoking_ncd_correlation", "critical_risk_countries",
                 "countries_on_track", "countries_with_target_data"]].rename(columns={
            "region_name": "Region", "countries": "Countries", "avg_smoking_pct": "Smoking %",
            "avg_male_smoking_pct": "Men %", "avg_female_smoking_pct": "Women %",
            "avg_ncd_premature_death_pct": "NCD death risk %", "smoking_ncd_correlation": "Correlation (r)",
            "critical_risk_countries": "Critical countries", "countries_on_track": "On track 2025",
            "countries_with_target_data": "With target data"}),
        hide_index=True,
        width="stretch",
    )

st.caption(
    "Source: WHO, Global Health Observatory (tobacco control and NCD indicators), accessed via the GHO "
    "OData API, with acknowledgement of the WHO member states that supplied the data. Not affiliated with WHO."
)
