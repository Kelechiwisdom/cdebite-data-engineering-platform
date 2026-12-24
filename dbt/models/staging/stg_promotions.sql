select
    upper(trim(PROMO_CODE)) as PROMO_CODE,
    trim(CAMPAIGN_NAME) as CAMPAIGN_NAME,
    lower(trim(DISCOUNT_TYPE)) as DISCOUNT_TYPE,
    {{ num('DISCOUNT_VALUE') }} as DISCOUNT_VALUE,
    {{ num('MIN_ORDER_SUBTOTAL') }} as MIN_ORDER_SUBTOTAL,
    {{ day('START_DATE') }} as START_DATE,
    {{ day('END_DATE') }} as END_DATE,
    initcap(trim(TARGET_CITY)) as TARGET_CITY
from {{ source('sheets', 'GOOGLE_SHEETS_MARKETING_CAMPAIGNS_PROMOS') }}
qualify row_number() over (partition by upper(trim(PROMO_CODE)) order by INGESTED_AT desc) = 1