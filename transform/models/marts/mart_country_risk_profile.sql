-- Composite smoking health-risk profile per country, for the most recent year where
-- both smoking prevalence and premature NCD mortality are observed (not projected).
with latest_year as (
    select max(year) as year
    from {{ ref('mart_country_year_risk') }}
    where smoking_pct is not null
      and ncd_premature_death_pct is not null
      and not has_projected_values
),

base as (
    select r.*
    from {{ ref('mart_country_year_risk') }} r
    join latest_year using (year)
    where r.smoking_pct is not null and r.ncd_premature_death_pct is not null
),

scored as (
    select
        *,
        (smoking_pct - avg(smoking_pct) over ()) / nullif(stddev_samp(smoking_pct) over (), 0) as smoking_z,
        (ncd_premature_death_pct - avg(ncd_premature_death_pct) over ())
            / nullif(stddev_samp(ncd_premature_death_pct) over (), 0) as ncd_z,
        ntile(4) over (order by smoking_pct) as smoking_quartile,
        ntile(4) over (order by ncd_premature_death_pct) as ncd_quartile
    from base
)

select
    country_code,
    country_name,
    region_name,
    year,
    smoking_pct,
    male_smoking_pct,
    female_smoking_pct,
    ncd_premature_death_pct,
    life_expectancy_years,
    round((smoking_z + ncd_z) / 2, 3) as composite_risk_score,
    rank() over (order by (smoking_z + ncd_z) / 2 desc) as risk_rank,
    case
        when smoking_quartile = 4 and ncd_quartile = 4 then 'Critical: high smoking, high NCD burden'
        when smoking_quartile >= 3 and ncd_quartile >= 3 then 'Elevated'
        when smoking_quartile >= 3 then 'High smoking, lower NCD burden'
        when ncd_quartile >= 3 then 'High NCD burden, lower smoking'
        else 'Lower risk'
    end as risk_tier
from scored
