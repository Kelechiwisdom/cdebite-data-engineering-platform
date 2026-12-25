with orders as (
    select ORDER_ID, USER_ID, coalesce(PROMO_CODE, 'NO_PROMO') as PROMO_CODE, PLACED_AT
    from {{ ref('stg_orders') }}
    where ORDER_STATUS = 'delivered' and PLACED_AT is not null
),
first_use as (
    select USER_ID, PROMO_CODE, min(PLACED_AT) as FIRST_USED_AT, count(*) as TIMES_USED
    from orders
    group by 1, 2
),
after_first as (
    select
        f.USER_ID,
        f.PROMO_CODE,
        f.TIMES_USED,
        count(o.ORDER_ID) as LATER_ORDERS,
        count_if(o.PROMO_CODE = 'NO_PROMO') as LATER_FULL_PRICE
    from first_use f
    left join orders o
      on o.USER_ID = f.USER_ID and o.PLACED_AT > f.FIRST_USED_AT
    group by 1, 2, 3
)
select
    PROMO_CODE,
    count(*) as CUSTOMERS,
    round(count_if(TIMES_USED = 1) / count(*), 3) as USED_ONCE_RATE,
    round(count_if(LATER_ORDERS > 0) / count(*), 3) as ORDERED_AGAIN_RATE,
    round(count_if(LATER_FULL_PRICE > 0) / count(*), 3) as FULL_PRICE_AGAIN_RATE
from after_first
group by 1