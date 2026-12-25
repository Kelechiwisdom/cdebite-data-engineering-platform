select o.ORDER_ID as PROBLEM_ID, 'order without restaurant' as PROBLEM
from {{ ref('stg_orders') }} o
left join {{ ref('stg_restaurants') }} r on o.RESTAURANT_ID = r.RESTAURANT_ID
where r.RESTAURANT_ID is null
union all
select p.PAYMENT_ID, 'payment without order'
from {{ ref('stg_payments') }} p
left join {{ ref('stg_orders') }} o on p.ORDER_ID = o.ORDER_ID
where o.ORDER_ID is null