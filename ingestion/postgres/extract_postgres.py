from datetime import datetime, timezone
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
from psycopg import sql

from postgres_ingestion import (
    get_database_credentials,
    connect_to_postgres
)


SCHEMA = "cde_capstone_project"

TABLES = [
    "users",
    "restaurants",
    "orders",
    "order_items",
    "payments",
    "couriers"
]

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = PROJECT_ROOT / "data" / "raw" / "postgres"


def extract_table(conn, table_name):

    print(f"\nExtracting: {SCHEMA}.{table_name}")

    query = sql.SQL("SELECT * FROM {}").format(
        sql.Identifier(SCHEMA, table_name)
    )

    with conn.cursor() as cursor:

        cursor.execute(query)

        columns = [
            column.name
            for column in cursor.description
        ]

        rows = cursor.fetchall()

    if not rows:
        print("Table is empty. Skipping Parquet export.")
        return 0

    extraction_time = datetime.now(timezone.utc)

    records = []

    for row in rows:

        record = dict(zip(columns, row))

        record["_cdebite_extracted_at"] = extraction_time

        records.append(record)

    arrow_table = pa.Table.from_pylist(records)

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    output_path = OUTPUT_DIR / f"{table_name}.parquet"

    temporary_path = OUTPUT_DIR / f"{table_name}.parquet.tmp"

    pq.write_table(
        arrow_table,
        temporary_path,
        compression="snappy"
    )

    temporary_path.replace(output_path)

    print(f"Rows extracted: {len(records)}")
    print(f"Saved: {output_path}")

    return len(records)


def main():

    print("Starting CDEBite PostgreSQL extraction...")

    credentials = get_database_credentials()

    totals = {}

    with connect_to_postgres(credentials) as conn:

        conn.read_only = True

        for table_name in TABLES:

            totals[table_name] = extract_table(
                conn,
                table_name
            )

    print("\nPostgreSQL Extraction Summary")

    for table_name, count in totals.items():
        print(f"{table_name}: {count} rows")

    print("\nExtraction completed successfully!")


if __name__ == "__main__":
    main()
