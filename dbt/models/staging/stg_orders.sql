select * replace (
    lower(trim(ORDER_STATUS)) as ORDER_STATUS,
    nullif(upper(trim(PROMO_CODE)), '') as PROMO_CODE,
    try_to_decimal(to_varchar(SUBTOTAL_AMOUNT), 12, 2) as SUBTOTAL_AMOUNT,
    try_to_decimal(to_varchar(DELIVERY_FEE), 12, 2) as DELIVERY_FEE,
    try_to_decimal(to_varchar(DISCOUNT_AMOUNT), 12, 2) as DISCOUNT_AMOUNT,
    try_to_decimal(to_varchar(TOTAL_AMOUNT), 12, 2) as TOTAL_AMOUNT
)
from {{ source('raw', 'POSTGRES_ORDERS') }}
qualify row_number() over (partition by ORDER_ID order by UPDATED_AT desc nulls last) = 1
