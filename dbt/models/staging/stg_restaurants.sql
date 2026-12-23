select * replace (
    trim(RESTAURANT_NAME) as RESTAURANT_NAME,
    initcap(trim(CUISINE_TYPE)) as CUISINE_TYPE,
    initcap(trim(CITY)) as CITY
)
from {{ source('raw', 'POSTGRES_RESTAURANTS') }}
qualify row_number() over (partition by RESTAURANT_ID order by UPDATED_AT desc nulls last) = 1
