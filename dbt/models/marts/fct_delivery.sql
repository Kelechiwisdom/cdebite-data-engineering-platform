select
    o.ORDER_ID,
    o.RESTAURANT_ID,
    o.COURIER_ID,
    r.CITY,
    o.PLACED_AT::date as DATE_DAY,
    hour(convert_timezone('UTC', 'Europe/Lisbon', o.PLACED_AT)) as LOCAL_HOUR,
    hour(convert_timezone('UTC', 'Europe/Lisbon', o.PLACED_AT)) in (12, 13, 19, 20, 21) as IS_PEAK,
    o.ORDER_STATUS,
    o.ORDER_STATUS = 'cancelled' as IS_CANCELLED,
    datediff('second', o.PLACED_AT, o.PICKED_UP_AT) / 60 as PREP_MINUTES,
    datediff('second', o.PICKED_UP_AT, o.DELIVERED_AT) / 60 as TRANSIT_MINUTES,
    datediff('second', o.PLACED_AT, o.DELIVERED_AT) / 60 as TOTAL_MINUTES,
    datediff('second', o.PLACED_AT, o.DELIVERED_AT) / 60 > 45 as IS_LATE,
    o.HAS_SHIFT_MATCH
from {{ ref('fct_order_margin') }} o
left join {{ ref('dim_restaurants') }} r
  on o.RESTAURANT_ID = r.RESTAURANT_ID