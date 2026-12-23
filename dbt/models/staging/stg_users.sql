select * replace (
    lower(trim(EMAIL)) as EMAIL,
    trim(FULL_NAME) as FULL_NAME,
    initcap(trim(CITY)) as CITY
)
from {{ source('raw', 'POSTGRES_USERS') }}
qualify row_number() over (partition by USER_ID order by UPDATED_AT desc nulls last) = 1
