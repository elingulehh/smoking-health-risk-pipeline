-- WHO publishes a point estimate with an uncertainty interval; the estimate must sit inside it.
select *
from {{ ref('stg_gho__facts') }}
where low is not null and high is not null
  and not (value between low and high)
