-- How strongly does a country's smoking prevalence track its premature NCD mortality?
-- Computed across countries for each year, with no lag and with a 10-year lag
-- (chronic disease shows up years after exposure).
-- Ecological correlation: it describes countries, not individuals, and is not causal.
{% set lags = [0, 10] %}

with r as (
    select country_code, year, smoking_pct, ncd_premature_death_pct
    from {{ ref('mart_country_year_risk') }}
)

{% for lag in lags %}
select
    outcome.year as outcome_year,
    {{ lag }} as lag_years,
    count(*) as n_countries,
    round(corr(exposure.smoking_pct, outcome.ncd_premature_death_pct), 3) as pearson_r,
    round(regr_slope(outcome.ncd_premature_death_pct, exposure.smoking_pct), 3) as slope_pp_per_smoking_pp,
    round(regr_r2(outcome.ncd_premature_death_pct, exposure.smoking_pct), 3) as r_squared
from r outcome
join r exposure
    on exposure.country_code = outcome.country_code
   and exposure.year = outcome.year - {{ lag }}
where exposure.smoking_pct is not null
  and outcome.ncd_premature_death_pct is not null
group by all
having count(*) >= 3
{% if not loop.last %}union all{% endif %}
{% endfor %}
