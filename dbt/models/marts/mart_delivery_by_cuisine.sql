with deliveries as (
    select d.*, r.CUISINE_TYPE
    from {{ ref('fct_delivery') }} d
    left join {{ ref('dim_restaurants') }} r
      on d.RESTAURANT_ID = r.RESTAURANT_ID
)
select
    CUISINE_TYPE,
    iff(grouping(CITY) = 1, 'All cities', CITY) as CITY,
    count(*) as ORDERS,
    round(count_if(IS_CANCELLED) / count(*), 3) as CANCELLATION_RATE,
    round(avg(PREP_MINUTES), 1) as AVG_PREP_MINUTES,
    round(avg(TRANSIT_MINUTES), 1) as AVG_TRANSIT_MINUTES,
    round(avg(TOTAL_MINUTES), 1) as AVG_TOTAL_MINUTES,
    round(count_if(IS_LATE) / nullif(count(TOTAL_MINUTES), 0), 3) as LATE_RATE
from deliveries
group by grouping sets ((CUISINE_TYPE), (CUISINE_TYPE, CITY))