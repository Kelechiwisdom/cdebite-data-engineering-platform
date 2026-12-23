select * replace (
    lower(trim(PAYMENT_STATUS)) as PAYMENT_STATUS,
    try_to_decimal(to_varchar(AMOUNT), 12, 2) as AMOUNT
)
from {{ source('raw', 'POSTGRES_PAYMENTS') }}
qualify row_number() over (partition by PAYMENT_ID order by UPDATED_AT desc nulls last) = 1
