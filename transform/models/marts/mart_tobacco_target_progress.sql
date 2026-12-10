-- Progress against the WHO global target: a {{ var('target_relative_reduction_pct') }}% relative
-- reduction in tobacco use between {{ var('target_baseline_year') }} and {{ var('target_year') }}.
with tobacco as (
    select country_code, year, value
    from {{ ref('fct_health_indicators') }}
    where indicator_key = 'tobacco_use_pct' and sex = 'both'
),

paired as (
    select
        country_code,
        max(value) filter (where year = {{ var('target_baseline_year') }}) as baseline_pct,
        max(value) filter (where year = {{ var('target_year') }}) as target_year_pct
    from tobacco
    group by all
)

select
    c.country_code,
    c.country_name,
    c.region_name,
    p.baseline_pct,
    p.target_year_pct,
    round(100 * (p.baseline_pct - p.target_year_pct) / nullif(p.baseline_pct, 0), 1) as relative_reduction_pct,
    round(100 * (p.baseline_pct - p.target_year_pct) / nullif(p.baseline_pct, 0), 1)
        >= {{ var('target_relative_reduction_pct') }} as on_track
from paired p
join {{ ref('dim_country') }} c using (country_code)
where p.baseline_pct is not null and p.target_year_pct is not null
