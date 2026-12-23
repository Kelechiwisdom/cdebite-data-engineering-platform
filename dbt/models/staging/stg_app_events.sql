select * replace (
    lower(trim(EVENT_NAME)) as EVENT_NAME,
    nullif(upper(trim(PROMO_CODE)), '') as PROMO_CODE,
    initcap(trim(CITY)) as CITY
)
from {{ source('raw', 'S3_APP_EVENTS') }}
qualify row_number() over (partition by EVENT_ID order by INGESTED_AT desc nulls last) = 1
