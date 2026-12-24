select COURIER_ID, CITY, VEHICLE_TYPE
from {{ ref('stg_couriers') }}