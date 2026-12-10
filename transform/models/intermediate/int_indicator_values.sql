-- Attach the friendly indicator key and category (exposure / outcome) from the seed catalogue.
select
    f.country_code,
    f.year,
    f.sex,
    i.indicator_key,
    i.category,
    f.value,
    f.low,
    f.high,
    f.is_projection
from {{ ref('stg_gho__facts') }} f
join {{ ref('indicators') }} i using (indicator_code)
