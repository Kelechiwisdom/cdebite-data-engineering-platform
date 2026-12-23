select
    trim(TICKET_ID) as TICKET_ID,
    upper(trim(ORDER_ID)) as ORDER_ID,
    {{ num('REFUND_AMOUNT') }} as REFUND_AMOUNT,
    lower(trim(STATUS)) as TICKET_STATUS
from {{ source('sheets', 'GOOGLE_SHEETS_SUPPORT_REFUNDS_DISPUTES') }}
qualify row_number() over (partition by TICKET_ID order by INGESTED_AT desc) = 1
