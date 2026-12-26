select
    initcap(trim(i.ITEM_CATEGORY)) as ITEM_CATEGORY,
    i.ITEM_NAME,
    count(distinct i.ORDER_ID) as ORDERS,
    sum(i.QUANTITY) as UNITS_SOLD,
    round(sum(i.LINE_TOTAL), 2) as SALES_EUR
from {{ ref('stg_order_items') }} i
join {{ ref('stg_orders') }} o
  on i.ORDER_ID = o.ORDER_ID
where o.ORDER_STATUS = 'delivered'
group by 1, 2