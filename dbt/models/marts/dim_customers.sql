select USER_ID, CITY
from {{ ref('stg_users') }}