with pings as (
    select
        upper(trim(to_varchar(ORDER_ID))) as ORDER_KEY,
        try_to_timestamp(to_varchar(PING_TIMESTAMP)) as PINGED_AT,
        try_to_double(to_varchar(LATITUDE)) as LAT,
        try_to_double(to_varchar(LONGITUDE)) as LON,
        try_to_double(to_varchar(SPEED_KMH)) as SPEED
    from {{ ref('stg_driver_gps_pings') }}
    where ORDER_ID is not null
      and try_to_double(to_varchar(LATITUDE)) between 36 and 43
      and try_to_double(to_varchar(LONGITUDE)) between -10 and -6
),
steps as (
    select
        *,
        lag(LAT) over (partition by ORDER_KEY order by PINGED_AT) as PREV_LAT,
        lag(LON) over (partition by ORDER_KEY order by PINGED_AT) as PREV_LON
    from pings
),
per_order as (
    select
        ORDER_KEY,
        count(*) as PINGS,
        sum(iff(PREV_LAT is null, 0, haversine(PREV_LAT, PREV_LON, LAT, LON))) as KM,
        avg(iff(SPEED between 0 and 120, SPEED, null)) as SPEED_KMH
    from steps
    group by 1
)
select
    d.CITY,
    c.VEHICLE_TYPE,
    count(*) as ORDERS_WITH_GPS,
    round(avg(p.PINGS), 1) as AVG_PINGS,
    round(avg(p.KM), 2) as AVG_KM,
    round(avg(p.SPEED_KMH), 1) as AVG_SPEED_KMH,
    round(avg(d.TRANSIT_MINUTES), 1) as AVG_TRANSIT_MINUTES
from per_order p
join {{ ref('fct_delivery') }} d
  on upper(trim(to_varchar(d.ORDER_ID))) = p.ORDER_KEY
left join {{ ref('dim_couriers') }} c
  on d.COURIER_ID = c.COURIER_ID
group by 1, 2