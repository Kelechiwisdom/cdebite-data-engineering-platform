select RESTAURANT_ID, RESTAURANT_NAME, CUISINE_TYPE, CITY
from {{ ref('stg_restaurants') }}