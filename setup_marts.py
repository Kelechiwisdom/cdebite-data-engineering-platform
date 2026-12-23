"""Run once from the project root, after setup_dbt.py."""
from pathlib import Path

FILES = {}

FILES["macros/parse.sql"] = """\
{% macro num(c) %}
try_to_decimal(replace(regexp_replace({{ c }}, '[^0-9.,-]', ''), ',', '.'), 12, 4)
{% endmacro %}

{% macro day(c) %}
coalesce(try_to_date(trim({{ c }}), 'YYYY-MM-DD'), try_to_date(trim({{ c }}), 'DD/MM/YYYY'),
         try_to_date(trim({{ c }}), 'DD-MM-YYYY'), try_to_date(trim({{ c }})))
{% endmacro %}

{% macro ts(c) %}
coalesce(try_to_timestamp_ntz(trim({{ c }}), 'YYYY-MM-DD HH24:MI:SS'),
         try_to_timestamp_ntz(trim({{ c }}), 'DD/MM/YYYY HH24:MI:SS'),
         try_to_timestamp_ntz(trim({{ c }}), 'DD/MM/YYYY HH24:MI'),
         try_to_timestamp_ntz(trim({{ c }})))
{% endmacro %}
"""

FILES["models/staging/stg_commission_contracts.sql"] = """\
select
    trim(CONTRACT_ID) as CONTRACT_ID,
    upper(trim(RESTAURANT_ID)) as RESTAURANT_ID,
    iff({{ num('COMMISSION_PCT') }} > 1, {{ num('COMMISSION_PCT') }} / 100,
        {{ num('COMMISSION_PCT') }}) as COMMISSION_RATE,
    {{ day('EFFECTIVE_FROM') }} as EFFECTIVE_FROM,
    {{ day('EFFECTIVE_TO') }} as EFFECTIVE_TO
from {{ source('sheets', 'GOOGLE_SHEETS_RESTAURANT_COMMISSION_CONTRACTS') }}
qualify row_number() over (partition by CONTRACT_ID order by INGESTED_AT desc) = 1
"""

FILES["models/staging/stg_courier_shifts.sql"] = """\
select
    trim(SHIFT_ID) as SHIFT_ID,
    upper(trim(COURIER_ID)) as COURIER_ID,
    {{ ts('SHIFT_START_TS') }} as SHIFT_START,
    {{ ts('SHIFT_END_TS') }} as SHIFT_END,
    {{ num('BASE_HOURLY_RATE') }} as BASE_HOURLY_RATE,
    {{ num('PEAK_BONUS_PER_ORDER') }} as PEAK_BONUS
from {{ source('sheets', 'GOOGLE_SHEETS_COURIER_SHIFTS_INCENTIVES') }}
qualify row_number() over (partition by SHIFT_ID order by INGESTED_AT desc) = 1
"""

FILES["models/staging/stg_refunds.sql"] = """\
select
    trim(TICKET_ID) as TICKET_ID,
    upper(trim(ORDER_ID)) as ORDER_ID,
    {{ num('REFUND_AMOUNT') }} as REFUND_AMOUNT,
    lower(trim(STATUS)) as TICKET_STATUS
from {{ source('sheets', 'GOOGLE_SHEETS_SUPPORT_REFUNDS_DISPUTES') }}
qualify row_number() over (partition by TICKET_ID order by INGESTED_AT desc) = 1
"""

FILES["models/staging/sheet_sources.yml"] = """\
version: 2
sources:
  - name: sheets
    database: CDEBITE
    schema: RAW
    tables:
      - name: GOOGLE_SHEETS_RESTAURANT_COMMISSION_CONTRACTS
      - name: GOOGLE_SHEETS_COURIER_SHIFTS_INCENTIVES
      - name: GOOGLE_SHEETS_SUPPORT_REFUNDS_DISPUTES
"""

FILES["models/marts/fct_order_margin.sql"] = """\
with orders as (
    select
        ORDER_ID, RESTAURANT_ID, COURIER_ID, PROMO_CODE, ORDER_STATUS,
        SUBTOTAL_AMOUNT, DELIVERY_FEE, DISCOUNT_AMOUNT,
        PLACED_AT::timestamp_ntz as PLACED_AT,
        PICKED_UP_AT::timestamp_ntz as PICKED_UP_AT,
        DELIVERED_AT::timestamp_ntz as DELIVERED_AT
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
            + iff(hour(o.PLACED_AT) in (12, 13, 19, 20, 21), coalesce(s.PEAK_BONUS, 0), 0),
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
"""

FILES["models/marts/schema.yml"] = """\
version: 2
models:
  - name: fct_order_margin
    columns:
      - name: ORDER_ID
        tests: [unique, not_null]
      - name: COMMISSION_REVENUE
        tests:
          - not_null:
              config:
                severity: warn
"""

for rel, text in FILES.items():
    path = Path("dbt") / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    print("created", path)
