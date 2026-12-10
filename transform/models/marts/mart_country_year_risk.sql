-- Wide table: one row per country per year with exposure and outcome side by side.
with f as (
    select * from {{ ref('fct_health_indicators') }}
),

both_sexes as (
    pivot (select country_code, year, indicator_key, value from f where sex = 'both')
    on indicator_key in (
        'tobacco_use_pct', 'smoking_pct', 'daily_smoking_pct',
        'ncd_premature_death_pct', 'ncd_death_rate_per_100k', 'life_expectancy_years'
    )
    using first(value)
),

smoking_by_sex as (
    select
        country_code,
        year,
        max(value) filter (where sex = 'male') as male_smoking_pct,
        max(value) filter (where sex = 'female') as female_smoking_pct
    from f
    where indicator_key = 'smoking_pct'
    group by all
),

flags as (
    select
        country_code,
        year,
        bool_or(is_interpolated) as has_interpolated_values,
        bool_or(is_projection) as has_projected_values
    from f
    where sex = 'both'
    group by all
)

select
    c.country_code,
    c.country_name,
    c.region_name,
    b.year,
    b.tobacco_use_pct,
    b.smoking_pct,
    b.daily_smoking_pct,
    s.male_smoking_pct,
    s.female_smoking_pct,
    round(s.male_smoking_pct - s.female_smoking_pct, 2) as smoking_sex_gap_pp,
    b.ncd_premature_death_pct,
    b.ncd_death_rate_per_100k,
    b.life_expectancy_years,
    fl.has_interpolated_values,
    fl.has_projected_values
from both_sexes b
join {{ ref('dim_country') }} c using (country_code)
left join smoking_by_sex s using (country_code, year)
left join flags fl using (country_code, year)
