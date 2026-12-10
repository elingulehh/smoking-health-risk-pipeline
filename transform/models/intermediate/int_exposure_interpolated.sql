-- WHO publishes tobacco estimates only for some years (2000, 2005, 2010, 2015, 2020, ...),
-- while outcomes are annual. Fill the gaps with straight-line interpolation so every
-- country-year can be compared, and flag the filled rows.
with known as (
    select * from {{ ref('int_indicator_values') }}
    where category = 'exposure'
),

bounds as (
    select country_code, sex, indicator_key, min(year) as min_year, max(year) as max_year
    from known
    group by all
),

spine as (
    select b.country_code, b.sex, b.indicator_key, y.year
    from bounds b,
    lateral (select unnest(range(b.min_year, b.max_year + 1)) as year) y
),

with_neighbours as (
    select
        s.country_code,
        s.sex,
        s.indicator_key,
        s.year,
        prev.year as prev_year,
        prev.value as prev_value,
        nxt.year as next_year,
        nxt.value as next_value,
        prev.is_projection or nxt.is_projection as is_projection
    from spine s
    asof left join known prev
        on s.country_code = prev.country_code
       and s.sex = prev.sex
       and s.indicator_key = prev.indicator_key
       and s.year >= prev.year
    asof left join known nxt
        on s.country_code = nxt.country_code
       and s.sex = nxt.sex
       and s.indicator_key = nxt.indicator_key
       and s.year <= nxt.year
)

select
    country_code,
    year,
    sex,
    indicator_key,
    case
        when prev_year = next_year then prev_value
        else prev_value + (next_value - prev_value) * (year - prev_year) / (next_year - prev_year)
    end as value,
    prev_year <> next_year as is_interpolated,
    is_projection
from with_neighbours
