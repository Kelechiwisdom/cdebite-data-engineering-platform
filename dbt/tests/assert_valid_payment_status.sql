select PAYMENT_ID, PAYMENT_STATUS
from {{ ref('stg_payments') }}
where PAYMENT_STATUS is null
   or PAYMENT_STATUS not in ('succeeded', 'failed')