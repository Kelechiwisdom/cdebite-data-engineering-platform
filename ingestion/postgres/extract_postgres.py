import json
import os
from datetime import datetime, timezone
from pathlib import Path

import boto3
import pyarrow as pa
import pyarrow.parquet as pq
from botocore.exceptions import ClientError
from dotenv import load_dotenv
from postgres_ingestion import connect_to_postgres, get_database_credentials
from psycopg import sql

load_dotenv()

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


def read_watermark(s3, bucket, table_name):
    key = f"raw/_state/postgres/{table_name}.json"
    try:
        body = s3.get_object(Bucket=bucket, Key=key)["Body"].read()
    except ClientError as error:
        if error.response["Error"]["Code"] == "NoSuchKey":
            return None
        raise
    return json.loads(body)["watermark"]


def extract_table(conn, table_name, watermark):
    table = sql.Identifier(SCHEMA, table_name)

    with conn.cursor() as cursor:
        cursor.execute(sql.SQL("SELECT * FROM {} LIMIT 0").format(table))
        names = [column.name for column in cursor.description]
        change_column = next(
            (name for name in ("updated_at", "created_at") if name in names),
            None,
        )

        query = sql.SQL("SELECT * FROM {}").format(table)
        params = None
        if watermark and change_column:
            column = sql.Identifier(change_column)
            query += sql.SQL(
                " WHERE {} >= %s::timestamptz - interval '1 hour' OR {} IS NULL"
            ).format(column, column)
            params = (watermark,)

        cursor.execute(query, params)
        rows = cursor.fetchall()

    mode = "incremental" if params else "full"
    print(f"{table_name}: {len(rows)} rows ({mode}, column: {change_column})")

    output_path = OUTPUT_DIR / f"{table_name}.parquet"
    if not rows:
        output_path.unlink(missing_ok=True)
        return

    extraction_time = datetime.now(timezone.utc)
    records = [
        {**dict(zip(names, row, strict=True)), "_cdebite_extracted_at": extraction_time}
        for row in rows
    ]

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    temporary_path = OUTPUT_DIR / f"{table_name}.parquet.tmp"
    pq.write_table(
        pa.Table.from_pylist(records), temporary_path, compression="snappy"
    )
    temporary_path.replace(output_path)


def main():
    bucket = os.environ["RAW_BUCKET"]
    s3 = boto3.client("s3")
    credentials = get_database_credentials()

    with connect_to_postgres(credentials) as conn:
        conn.read_only = True
        for table_name in TABLES:
            watermark = read_watermark(s3, bucket, table_name)
            extract_table(conn, table_name, watermark)


if __name__ == "__main__":
    main()
