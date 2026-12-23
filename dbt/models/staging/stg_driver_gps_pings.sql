select * replace (
    lower(trim(COURIER_STATUS)) as COURIER_STATUS
)
from {{ source('raw', 'S3_DRIVER_GPS_PINGS') }}
qualify row_number() over (partition by PING_ID order by RECEIVED_AT desc nulls last) = 1
