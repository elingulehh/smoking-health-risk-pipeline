-- Long-format fact table. Grain: country x year x sex x indicator.
-- Exposure indicators come from the interpolated series; outcomes are as published.
select
    country_code,
    year,
    sex,
    indicator_key,
    round(value, 2) as value,
    is_interpolated,
    is_projection
from {{ ref('int_exposure_interpolated') }}

union all

select
    country_code,
    year,
    sex,
    indicator_key,
    value,
    false as is_interpolated,
    is_projection
from {{ ref('int_indicator_values') }}
where category = 'outcome'
