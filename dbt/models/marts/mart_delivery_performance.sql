select
    CITY,
    LOCAL_HOUR,
    IS_PEAK,
    count(*) as ORDERS,
    count_if(IS_CANCELLED) as CANCELLED_ORDERS,
    count_if(IS_CANCELLED) / count(*) as CANCELLATION_RATE,
    avg(PREP_MINUTES) as AVG_PREP_MINUTES,
    avg(TRANSIT_MINUTES) as AVG_TRANSIT_MINUTES,
    avg(TOTAL_MINUTES) as AVG_TOTAL_MINUTES,
    count_if(IS_LATE) / nullif(count(TOTAL_MINUTES), 0) as LATE_RATE,
    count_if(HAS_SHIFT_MATCH and ORDER_STATUS = 'delivered')
        / nullif(count_if(ORDER_STATUS = 'delivered'), 0) as SHIFT_COVERAGE
from {{ ref('fct_delivery') }}
group by CITY, LOCAL_HOUR, IS_PEAK