select
    payload ->> 'Code' as country_code,
    payload ->> 'Title' as country_name,
    payload ->> 'ParentCode' as region_code,
    payload ->> 'ParentTitle' as region_name
from {{ source('raw', 'gho_countries') }}
