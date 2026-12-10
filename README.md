# Smoking Health Risk Analysis & Automation

An end-to-end, fully automated data pipeline that tracks **tobacco smoking** and the
**health burden linked to it** for every WHO member state, then ranks countries by a
composite smoking health-risk score and measures progress against the WHO 2025
tobacco-reduction target.

It runs itself: every Monday a GitHub Actions workflow pulls the latest WHO estimates,
rebuilds and tests the warehouse, refreshes the dashboard data and rewrites
[`REPORT.md`](REPORT.md) with the headline findings. If anything breaks, it opens an issue.

**Stack:** Python · DuckDB · dbt · GitHub Actions · Streamlit · Altair

![Dashboard on the latest WHO data](docs/dashboard.png)

## Architecture

```mermaid
flowchart LR
    A[WHO GHO OData API<br/>5 indicators, ~195 countries] -->|Python extract<br/>retries + pagination| B[(DuckDB<br/>raw schema)]
    B -->|dbt staging<br/>typing, sex-code normalisation| C[staging views]
    C -->|dbt intermediate<br/>linear interpolation of survey years| D[intermediate views]
    D -->|dbt marts<br/>risk scores, target progress, correlations| E[(marts tables)]
    E -->|export| F[Parquet files<br/>versioned in git]
    F --> G[Streamlit dashboard]
    F --> H[REPORT.md<br/>auto-generated findings]
    S[GitHub Actions<br/>weekly cron] -.orchestrates.-> A
    S -.-> E
    S -.on failure.-> I[GitHub issue]
```

## What the pipeline answers

| Question | Mart |
|---|---|
| How has smoking changed in each country since 2000, by sex? | `mart_country_year_risk` |
| Which countries combine high smoking with a high premature NCD death rate? | `mart_country_risk_profile` |
| Who is on track for the WHO target of a 30% relative cut in tobacco use (2010 to 2025)? | `mart_tobacco_target_progress` |
| Across countries, how closely does smoking track premature NCD mortality, now and 10 years later? | `mart_exposure_outcome_correlation` |
| Which WHO regions carry the most risk, and where do smoking and NCD deaths move together? | `mart_region_summary` |

## Data

All data comes from the [WHO Global Health Observatory](https://www.who.int/data/gho) via its
free [OData API](https://www.who.int/data/gho/info/gho-odata-api). No API key is needed.

| Role | Indicator code | Indicator |
|---|---|---|
| Exposure | `M_Est_tob_curr_std` | Current tobacco use prevalence, age-standardized (%) |
| Exposure | `M_Est_smk_curr_std` | Current tobacco smoking prevalence, age-standardized (%) |
| Outcome | `NCDMORT3070` | Probability of dying age 30-70 from CVD, cancer, diabetes or chronic respiratory disease (%) |
| Outcome | `WHS2_131` | Age-standardized NCD mortality rate (per 100 000) |
| Outcome | `WHOSIS_000001` | Life expectancy at birth (years) |

**Licence and citation.** WHO data is used under the
[WHO terms for data compilations](https://www.who.int/about/policies/publishing/data-policy/terms-and-conditions),
which permit non-commercial use for public health purposes with attribution. Source:
*WHO, Global Health Observatory, tobacco control and noncommunicable disease indicators, 2026,
accessed via the GHO OData API*, with acknowledgement of the WHO member states that supplied the
underlying survey and vital-registration data. This project is not affiliated with or endorsed by WHO.

## Engineering highlights

- **Idempotent, atomic loads.** Each indicator is swapped in inside one transaction; an empty API
  response is refused rather than wiping good data.
- **Change detection.** A content hash of the measured values (ignoring ids and publish timestamps)
  is logged per run, so WHO re-publishing identical numbers is not treated as new data.
- **Raw layer stays schema-flexible.** API records land as JSON; dbt owns typing and naming.
- **Gap filling with lineage.** WHO publishes tobacco estimates only for survey years. An `ASOF JOIN`
  interpolates the years in between, and every filled or projected value is flagged.
- **50 automated data tests:** uniqueness of every grain, referential integrity, accepted values,
  range checks, a custom "estimate sits inside its uncertainty interval" test, and source freshness.
- **CI without the network.** Pull requests run the full pipeline on synthetic fixtures that mirror
  the API's exact shape ([`tests/fixtures`](tests/fixtures)).
- **Analysis is code.** The risk score, target progress and lagged correlations are SQL models,
  versioned and tested like everything else.

## Project layout

```
ingestion/          extract (WHO API client), load (DuckDB), export (Parquet)
transform/          dbt project: staging -> intermediate -> marts, seeds, custom tests
analysis/report.py  writes REPORT.md from the marts
dashboard/app.py    Streamlit dashboard
tests/              pytest unit tests and synthetic API fixtures
.github/workflows/  ci.yml (every PR) and pipeline.yml (weekly schedule)
data/marts/         Parquet outputs, committed by the pipeline
```

## Run it yourself

```bash
git clone <this repo> && cd smoking-health-risk-pipeline
python -m venv .venv && source .venv/bin/activate
make install
make pipeline     # ingest from WHO, dbt build + tests, export, report
make dashboard    # open http://localhost:8501
```

Offline? `make demo` runs the whole thing on the synthetic fixtures. `make docs` opens the dbt
lineage graph.

## Method notes and limits

- Tobacco figures are WHO **modelled, age-standardized estimates**; values after the latest
  national survey are projections and are flagged as such.
- The composite risk score is the mean of the z-scores of smoking prevalence and premature NCD
  mortality across countries in the latest fully observed year. It is a ranking aid, not a
  clinical risk model.
- NCD mortality has many drivers besides tobacco (diet, alcohol, air pollution, health-system
  access). Correlations here are **ecological**: they describe countries, not individuals, and do
  not establish causation.

## Findings (WHO data as of December 2026)

The numbers below come from the first full run. [`REPORT.md`](REPORT.md) is rewritten with the
latest figures every week.

1. **Smoking alone does not explain where people die early from NCDs.** Across 161 countries the
   correlation between smoking prevalence and the probability of dying aged 30-70 from NCDs is
   close to zero (r = 0.01 in 2023, and still about zero with a 10-year lag). Richer countries
   tend to smoke more but treat NCDs better, which hides tobacco's effect at country level.
2. **The link is strong in the Western Pacific.** Within that region r = 0.72, and the countries
   with the highest composite risk are mostly Pacific island states (Solomon Islands, Kiribati,
   Vanuatu, Fiji) where both smoking and premature NCD deaths are high.
3. **Africa is the region doing best on the WHO target.** 25 of 40 African countries are on
   track for a 30% cut in tobacco use between 2010 and 2025, against 11 of 50 in Europe and 3 of
   17 in the Eastern Mediterranean. Globally, 63 of 167 countries are on track.
4. **Kenya is on track, but its NCD burden is rising anyway.** Tobacco use is projected to fall
   from 14.8% (2010) to 9.3% (2025), a 37% relative cut. Over 2000-2023 smoking fell from 17.7%
   to 7.6%, yet the age-standardized NCD death rate rose from 818 to 1,000 per 100,000.
5. **Smoking in East Africa is overwhelmingly male.** In Kenya 14.1% of men smoke against 1.1%
   of women (2023). South Africa is the outlier in the region at 38.6% of men, and it is the
   only country in the comparison whose tobacco use is not falling.

## Recommendations

**For public health planning**

- Aim cessation support at men, who account for almost all smoking in East Africa.
- In Kenya, keep tobacco control going but widen NCD prevention beyond tobacco (blood pressure,
  diabetes screening, diet, alcohol, air quality), because NCD deaths are rising while smoking falls.
- Put tobacco-control resources first where smoking and NCD deaths move together: the Western
  Pacific cluster and the "Critical" tier in `mart_country_risk_profile`.
- Use the target-progress mart to pick peers: Rwanda, Tanzania and Uganda cut tobacco use by more
  than 50% since 2010, which makes them useful comparisons for countries that are off track.

**For the analysis itself**

- Country averages cannot measure individual risk. The next step is individual-level survey data
  (WHO STEPS or the Global Adult Tobacco Survey) to estimate risk by age, sex and habit.
- Add confounders (income, health spending, alcohol, air pollution) and model NCD mortality with
  them, so tobacco's share of the burden can be separated out.
