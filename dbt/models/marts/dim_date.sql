select distinct
    PLACED_AT::date as DATE_DAY,
    year(PLACED_AT) as YEAR,
    month(PLACED_AT) as MONTH,
    dayname(PLACED_AT) as DAY_NAME,
    dayofweekiso(PLACED_AT) in (6, 7) as IS_WEEKEND
from {{ ref('fct_order_margin') }}
where PLACED_AT is not null