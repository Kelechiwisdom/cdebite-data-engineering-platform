select
    CITY,
    lower(trim(DEVICE_PLATFORM)) as DEVICE_PLATFORM,
    count(distinct iff(EVENT_NAME = 'app_opened', SESSION_ID, null)) as APP_OPENS,
    count(distinct iff(EVENT_NAME = 'restaurant_viewed', SESSION_ID, null)) as RESTAURANT_VIEWS,
    count(distinct iff(EVENT_NAME = 'item_added', SESSION_ID, null)) as ITEMS_ADDED,
    count(distinct iff(EVENT_NAME = 'checkout_started', SESSION_ID, null)) as CHECKOUTS,
    count(distinct iff(EVENT_NAME = 'order_placed', SESSION_ID, null)) as ORDERS_PLACED
from {{ ref('stg_app_events') }}
group by 1, 2