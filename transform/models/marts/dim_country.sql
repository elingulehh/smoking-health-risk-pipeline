select
    country_code,
    country_name,
    region_code,
    region_name
from {{ ref('stg_gho__countries') }}
