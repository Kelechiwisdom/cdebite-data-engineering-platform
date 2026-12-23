select * replace (
    initcap(trim(CITY)) as CITY,
    lower(trim(VEHICLE_TYPE)) as VEHICLE_TYPE
)
from {{ source('raw', 'POSTGRES_COURIERS') }}
qualify row_number() over (partition by COURIER_ID order by CREATED_AT desc nulls last) = 1
