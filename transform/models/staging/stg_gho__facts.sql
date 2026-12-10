-- Typed, renamed WHO facts. Sex codes changed format over time (BTSX vs SEX_BTSX), so normalise them.
with source as (
    select * from {{ source('raw', 'gho_facts') }}
)

select
    fact_id,
    indicator_code,
    payload ->> 'SpatialDim' as country_code,
    cast(payload ->> 'TimeDim' as integer) as year,
    case regexp_replace(payload ->> 'Dim1', '^SEX_', '')
        when 'BTSX' then 'both'
        when 'MLE' then 'male'
        when 'FMLE' then 'female'
    end as sex,
    cast(payload ->> 'NumericValue' as double) as value,
    cast(payload ->> 'Low' as double) as low,
    cast(payload ->> 'High' as double) as high,
    -- WHO flags modelled future years in the comment; also treat any future year as a projection.
    coalesce(payload ->> 'Comments' ilike '%projection%', false)
        or cast(payload ->> 'TimeDim' as integer) > year(current_date) as is_projection,
    _loaded_at
from source
where payload ->> 'NumericValue' is not null
