with paid as (
    select
        ORDER_ID,
        count(*) as PAYMENT_ATTEMPTS,
        count_if(PAYMENT_STATUS = 'succeeded') as SUCCESSFUL_PAYMENTS,
        sum(iff(PAYMENT_STATUS = 'succeeded', AMOUNT, 0)) as PAID_AMOUNT
    from {{ ref('stg_payments') }}
    group by ORDER_ID
),
joined as (
    select
        o.ORDER_ID,
        o.ORDER_STATUS,
        o.TOTAL_AMOUNT,
        coalesce(p.PAYMENT_ATTEMPTS, 0) as PAYMENT_ATTEMPTS,
        coalesce(p.SUCCESSFUL_PAYMENTS, 0) as SUCCESSFUL_PAYMENTS,
        coalesce(p.PAID_AMOUNT, 0) as PAID_AMOUNT,
        m.REFUND_COST as REFUND_AMOUNT
    from {{ ref('stg_orders') }} o
    left join paid p on o.ORDER_ID = p.ORDER_ID
    left join {{ ref('fct_order_margin') }} m on o.ORDER_ID = m.ORDER_ID
)
select
    *,
    case
        when ORDER_STATUS <> 'cancelled' and SUCCESSFUL_PAYMENTS = 0 then 'missing_payment'
        when SUCCESSFUL_PAYMENTS > 1 then 'paid_more_than_once'
        when SUCCESSFUL_PAYMENTS = 1 and abs(PAID_AMOUNT - TOTAL_AMOUNT) > 0.01 then 'amount_mismatch'
        when REFUND_AMOUNT > PAID_AMOUNT then 'refund_exceeds_payment'
        else 'ok'
    end as RECONCILIATION_STATUS
from joined