select
    trim(SHIFT_ID) as SHIFT_ID,
    upper(trim(COURIER_ID)) as COURIER_ID,
    {{ ts('SHIFT_START_TS') }} as SHIFT_START,
    {{ ts('SHIFT_END_TS') }} as SHIFT_END,
    {{ num('BASE_HOURLY_RATE') }} as BASE_HOURLY_RATE,
    {{ num('PEAK_BONUS_PER_ORDER') }} as PEAK_BONUS
from {{ source('sheets', 'GOOGLE_SHEETS_COURIER_SHIFTS_INCENTIVES') }}
qualify row_number() over (partition by SHIFT_ID order by INGESTED_AT desc) = 1
