select * replace (
    initcap(trim(CITY)) as CITY,
    lower(trim(VEHICLE_TYPE)) as VEHICLE_TYPE,
    iff(length(regexp_replace(split_part(lower(PHONE_NUMBER), 'x', 1), '[^0-9]', '')) >= 10,
        right(regexp_replace(split_part(lower(PHONE_NUMBER), 'x', 1), '[^0-9]', ''), 10),
        null) as PHONE_NUMBER
)
from {{ source('raw', 'POSTGRES_COURIERS') }}
qualify row_number() over (partition by COURIER_ID order by CREATED_AT desc nulls last) = 1