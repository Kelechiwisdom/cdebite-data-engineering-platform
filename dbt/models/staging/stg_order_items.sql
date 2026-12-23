select * replace (
    trim(ITEM_NAME) as ITEM_NAME,
    try_to_decimal(to_varchar(LINE_TOTAL), 12, 2) as LINE_TOTAL
)
from {{ source('raw', 'POSTGRES_ORDER_ITEMS') }}
qualify row_number() over (partition by ORDER_ITEM_ID order by CREATED_AT desc nulls last) = 1
