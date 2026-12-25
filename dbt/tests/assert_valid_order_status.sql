select ORDER_ID, ORDER_STATUS
from {{ ref('stg_orders') }}
where ORDER_STATUS is null
   or ORDER_STATUS not in ('placed', 'preparing', 'picked_up', 'delivered', 'cancelled')