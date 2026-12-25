select ORDER_ID
from {{ ref('stg_orders') }}
where SUBTOTAL_AMOUNT < 0
   or DELIVERY_FEE < 0
   or DISCOUNT_AMOUNT < 0
   or TOTAL_AMOUNT < 0