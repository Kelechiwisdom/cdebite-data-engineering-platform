select
    coalesce(o.PROMO_CODE, 'NO_PROMO') as PROMO_CODE,
    count(*) as ORDERS,
    count_if(o.ORDER_STATUS = 'delivered') as DELIVERED_ORDERS,
    sum(o.DISCOUNT_COST) as DISCOUNT_COST,
    sum(o.CONTRIBUTION_MARGIN) as CONTRIBUTION_MARGIN,
    sum(o.CONTRIBUTION_MARGIN) / nullif(count_if(o.ORDER_STATUS = 'delivered'), 0) as MARGIN_PER_DELIVERY,
    count_if(p.PROMO_CODE is not null and (
        o.SUBTOTAL_AMOUNT < p.MIN_ORDER_SUBTOTAL
        or o.PLACED_AT::date not between p.START_DATE and p.END_DATE
        or (p.TARGET_CITY <> 'All' and p.TARGET_CITY <> r.CITY)
    )) as ORDERS_BREAKING_RULES
from {{ ref('fct_order_margin') }} o
left join {{ ref('stg_promotions') }} p on o.PROMO_CODE = p.PROMO_CODE
left join {{ ref('dim_restaurants') }} r on o.RESTAURANT_ID = r.RESTAURANT_ID
group by 1