select * replace (
    lower(trim(EVENT_NAME)) as EVENT_NAME,
    nullif(upper(trim(PROMO_CODE)), '') as PROMO_CODE,
    initcap(trim(CITY)) as CITY
),
    try_to_decimal(to_varchar(try_parse_json(to_varchar(EVENT_PROPERTIES)):cart_value), 12, 2) as CART_VALUE,
    try_to_number(to_varchar(try_parse_json(to_varchar(EVENT_PROPERTIES)):item_count)) as ITEM_COUNT
from {{ source('raw', 'S3_APP_EVENTS') }}
qualify row_number() over (partition by EVENT_ID order by INGESTED_AT desc nulls last) = 1
