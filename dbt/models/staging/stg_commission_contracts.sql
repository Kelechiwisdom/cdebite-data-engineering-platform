select
    trim(CONTRACT_ID) as CONTRACT_ID,
    upper(trim(RESTAURANT_ID)) as RESTAURANT_ID,
    iff({{ num('COMMISSION_PCT') }} > 1, {{ num('COMMISSION_PCT') }} / 100,
        {{ num('COMMISSION_PCT') }}) as COMMISSION_RATE,
    {{ day('EFFECTIVE_FROM') }} as EFFECTIVE_FROM,
    {{ day('EFFECTIVE_TO') }} as EFFECTIVE_TO
from {{ source('sheets', 'GOOGLE_SHEETS_RESTAURANT_COMMISSION_CONTRACTS') }}
qualify row_number() over (partition by CONTRACT_ID order by INGESTED_AT desc) = 1
