"""Run once from the project root. Creates the dbt project in ./dbt."""
from pathlib import Path

FILES = {}

FILES["dbt_project.yml"] = """\
name: cdebite
version: "1.0.0"
profile: cdebite
model-paths: ["models"]
models:
  cdebite:
    staging:
      +materialized: view
    marts:
      +materialized: table
"""

FILES["profiles.yml"] = """\
cdebite:
  target: dev
  outputs:
    dev:
      type: snowflake
      account: "{{ env_var('SNOWFLAKE_ACCOUNT') }}"
      user: "{{ env_var('SNOWFLAKE_USER') }}"
      password: "{{ env_var('SNOWFLAKE_PASSWORD') }}"
      role: ACCOUNTADMIN
      warehouse: CDEBITE_WH
      database: CDEBITE
      schema: ANALYTICS
      threads: 4
"""

# name: (raw table, key, newest-first column, cleaned columns)
MODELS = {
    "stg_users": ("POSTGRES_USERS", "USER_ID", "UPDATED_AT", {
        "EMAIL": "lower(trim(EMAIL))",
        "FULL_NAME": "trim(FULL_NAME)",
        "CITY": "initcap(trim(CITY))"}),
    "stg_restaurants": ("POSTGRES_RESTAURANTS", "RESTAURANT_ID", "UPDATED_AT", {
        "RESTAURANT_NAME": "trim(RESTAURANT_NAME)",
        "CUISINE_TYPE": "initcap(trim(CUISINE_TYPE))",
        "CITY": "initcap(trim(CITY))"}),
    "stg_orders": ("POSTGRES_ORDERS", "ORDER_ID", "UPDATED_AT", {
        "ORDER_STATUS": "lower(trim(ORDER_STATUS))",
        "PROMO_CODE": "nullif(upper(trim(PROMO_CODE)), '')",
        **{c: f"try_to_decimal(to_varchar({c}), 12, 2)" for c in
           ["SUBTOTAL_AMOUNT", "DELIVERY_FEE", "DISCOUNT_AMOUNT", "TOTAL_AMOUNT"]}}),
    "stg_order_items": ("POSTGRES_ORDER_ITEMS", "ORDER_ITEM_ID", "CREATED_AT", {
        "ITEM_NAME": "trim(ITEM_NAME)",
        "LINE_TOTAL": "try_to_decimal(to_varchar(LINE_TOTAL), 12, 2)"}),
    "stg_payments": ("POSTGRES_PAYMENTS", "PAYMENT_ID", "UPDATED_AT", {
        "PAYMENT_STATUS": "lower(trim(PAYMENT_STATUS))",
        "AMOUNT": "try_to_decimal(to_varchar(AMOUNT), 12, 2)"}),
    "stg_couriers": ("POSTGRES_COURIERS", "COURIER_ID", "CREATED_AT", {
        "CITY": "initcap(trim(CITY))",
        "VEHICLE_TYPE": "lower(trim(VEHICLE_TYPE))"}),
    "stg_app_events": ("S3_APP_EVENTS", "EVENT_ID", "INGESTED_AT", {
        "EVENT_NAME": "lower(trim(EVENT_NAME))",
        "PROMO_CODE": "nullif(upper(trim(PROMO_CODE)), '')",
        "CITY": "initcap(trim(CITY))"}),
    "stg_driver_gps_pings": ("S3_DRIVER_GPS_PINGS", "PING_ID", "RECEIVED_AT", {
        "COURIER_STATUS": "lower(trim(COURIER_STATUS))"}),
}

for name, (table, key, order_col, cols) in MODELS.items():
    replaced = ",\n    ".join(f"{expr} as {col}" for col, expr in cols.items())
    FILES[f"models/staging/{name}.sql"] = (
        f"select * replace (\n    {replaced}\n)\n"
        f"from {{{{ source('raw', '{table}') }}}}\n"
        f"qualify row_number() over (partition by {key} order by {order_col} desc nulls last) = 1\n")

sources = "version: 2\nsources:\n  - name: raw\n    database: CDEBITE\n    schema: RAW\n    tables:\n"
sources += "".join(f"      - name: {m[0]}\n" for m in MODELS.values())
FILES["models/staging/sources.yml"] = sources

tests = "version: 2\nmodels:\n"
for name, (_, key, _, _) in MODELS.items():
    tests += f"  - name: {name}\n    columns:\n      - name: {key}\n        tests: [unique, not_null]\n"
FILES["models/staging/schema.yml"] = tests

root = Path("dbt")
for rel, text in FILES.items():
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    print("created", path)
(root / "models" / "marts").mkdir(exist_ok=True)