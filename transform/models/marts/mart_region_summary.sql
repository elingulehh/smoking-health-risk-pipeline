-- Grain: WHO region. Where do smoking and premature NCD mortality move together, and
-- how is each region doing against the 2025 tobacco target?
with profile as (
    select * from {{ ref('mart_country_risk_profile') }}
),

target as (
    select
        region_name,
        count(*) as countries_with_target_data,
        count(*) filter (where on_track) as countries_on_track,
        round(median(relative_reduction_pct), 1) as median_relative_reduction_pct
    from {{ ref('mart_tobacco_target_progress') }}
    group by all
)

select
    p.region_name,
    any_value(p.year) as year,
    count(*) as countries,
    round(avg(p.smoking_pct), 1) as avg_smoking_pct,
    round(avg(p.male_smoking_pct), 1) as avg_male_smoking_pct,
    round(avg(p.female_smoking_pct), 1) as avg_female_smoking_pct,
    round(avg(p.ncd_premature_death_pct), 1) as avg_ncd_premature_death_pct,
    round(corr(p.smoking_pct, p.ncd_premature_death_pct), 2) as smoking_ncd_correlation,
    count(*) filter (where p.risk_tier like 'Critical%') as critical_risk_countries,
    t.countries_with_target_data,
    t.countries_on_track,
    t.median_relative_reduction_pct
from profile p
left join target t using (region_name)
group by p.region_name, t.countries_with_target_data, t.countries_on_track, t.median_relative_reduction_pct
