{% macro num(c) %}
try_to_decimal(replace(regexp_replace({{ c }}, '[^0-9.,-]', ''), ',', '.'), 12, 4)
{% endmacro %}

{% macro day(c) %}
coalesce(try_to_date(trim({{ c }}), 'YYYY-MM-DD'), try_to_date(trim({{ c }}), 'DD/MM/YYYY'),
         try_to_date(trim({{ c }}), 'DD-MM-YYYY'), try_to_date(trim({{ c }})))
{% endmacro %}

{% macro ts(c) %}
coalesce(try_to_timestamp_ntz(trim({{ c }}), 'YYYY-MM-DD HH24:MI:SS'),
         try_to_timestamp_ntz(trim({{ c }}), 'DD/MM/YYYY HH24:MI:SS'),
         try_to_timestamp_ntz(trim({{ c }}), 'DD/MM/YYYY HH24:MI'),
         try_to_timestamp_ntz(trim({{ c }})))
{% endmacro %}
