with orders as (
    select
        ORDER_ID, RESTAURANT_ID, COURIER_ID, PROMO_CODE, ORDER_STATUS,
        SUBTOTAL_AMOUNT, DELIVERY_FEE, DISCOUNT_AMOUNT,
        convert_timezone('UTC', PLACED_AT)::timestamp_ntz as PLACED_AT,
        convert_timezone('UTC', PICKED_UP_AT)::timestamp_ntz as PICKED_UP_AT,
        convert_timezone('UTC', DELIVERED_AT)::timestamp_ntz as DELIVERED_AT
    from {{ ref('stg_orders') }}
),
commission as (
    select o.ORDER_ID, c.COMMISSION_RATE
    from orders o
    join {{ ref('stg_commission_contracts') }} c
      on c.RESTAURANT_ID = upper(trim(o.RESTAURANT_ID::varchar))
     and o.PLACED_AT::date >= c.EFFECTIVE_FROM
     and o.PLACED_AT::date <= coalesce(c.EFFECTIVE_TO, '9999-12-31'::date)
    qualify row_number() over (partition by o.ORDER_ID order by c.EFFECTIVE_FROM desc) = 1
),
shift as (
    select o.ORDER_ID, s.BASE_HOURLY_RATE, s.PEAK_BONUS
    from orders o
    join {{ ref('stg_courier_shifts') }} s
      on s.COURIER_ID = upper(trim(o.COURIER_ID::varchar))
     and o.PICKED_UP_AT between s.SHIFT_START and s.SHIFT_END
    qualify row_number() over (partition by o.ORDER_ID order by s.SHIFT_START desc) = 1
),
refunds as (
    select ORDER_ID, sum(REFUND_AMOUNT) as REFUND_AMOUNT
    from {{ ref('stg_refunds') }}
    where coalesce(TICKET_STATUS, '') not in ('rejected', 'denied', 'declined', 'open', 'pending')
    group by ORDER_ID
),
joined as (
    select
        o.*,
        c.COMMISSION_RATE,
        s.ORDER_ID is not null as HAS_SHIFT_MATCH,
        iff(o.ORDER_STATUS = 'delivered', o.SUBTOTAL_AMOUNT * c.COMMISSION_RATE, 0) as COMMISSION_REVENUE,
        iff(o.ORDER_STATUS = 'delivered', coalesce(o.DELIVERY_FEE, 0), 0) as DELIVERY_REVENUE,
        iff(o.ORDER_STATUS = 'delivered', coalesce(o.DISCOUNT_AMOUNT, 0), 0) as DISCOUNT_COST,
        coalesce(r.REFUND_AMOUNT, 0) as REFUND_COST,
        iff(o.ORDER_STATUS = 'delivered',
            coalesce(s.BASE_HOURLY_RATE * datediff('second', o.PICKED_UP_AT, o.DELIVERED_AT) / 3600, 0)
            + iff(hour(convert_timezone('UTC', 'Europe/Lisbon', o.PLACED_AT)) in (12, 13, 19, 20, 21),
                  coalesce(s.PEAK_BONUS, 0), 0),
            0) as COURIER_COST
    from orders o
    left join commission c on o.ORDER_ID = c.ORDER_ID
    left join shift s on o.ORDER_ID = s.ORDER_ID
    left join refunds r on upper(trim(o.ORDER_ID::varchar)) = r.ORDER_ID
)
select
    *,
    COMMISSION_REVENUE + DELIVERY_REVENUE - DISCOUNT_COST - REFUND_COST - COURIER_COST
        as CONTRIBUTION_MARGIN
from joined