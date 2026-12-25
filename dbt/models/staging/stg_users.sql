select * replace (
    lower(trim(EMAIL)) as EMAIL,
    trim(FULL_NAME) as FULL_NAME,
    initcap(trim(CITY)) as CITY,
    iff(length(regexp_replace(split_part(lower(PHONE_NUMBER), 'x', 1), '[^0-9]', '')) >= 10,
        right(regexp_replace(split_part(lower(PHONE_NUMBER), 'x', 1), '[^0-9]', ''), 10),
        null) as PHONE_NUMBER
)
from {{ source('raw', 'POSTGRES_USERS') }}
qualify row_number() over (partition by USER_ID order by UPDATED_AT desc nulls last) = 1