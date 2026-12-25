import json
import os
import re
import tempfile
from decimal import Decimal

import boto3
import pandas as pd
import snowflake.connector
from dotenv import load_dotenv
from snowflake.connector.pandas_tools import write_pandas

load_dotenv()


def clean(col):
    return re.sub(r"\W+", "_", col.strip()).strip("_").upper()


def list_files(s3, bucket):
    """Group the raw Parquet files by target table, with each file's version."""
    tables = {}
    pages = s3.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix="raw/")
    for page in pages:
        for obj in page.get("Contents", []):
            key = obj["Key"]
            if key.endswith(".parquet"):
                _, source, name = key.split("/")[:3]
                table = clean(f"{source}_{name.removesuffix('.parquet')}")
                tables.setdefault(table, {})[key] = obj["ETag"].strip('"')
    return tables


def loaded_files(cursor, table):
    """Return {file: version} already in the table, or None if it needs a full load."""
    cursor.execute(
        "SELECT COUNT(*) FROM CDEBITE.INFORMATION_SCHEMA.COLUMNS "
        "WHERE TABLE_SCHEMA = 'RAW' AND TABLE_NAME = %s AND COLUMN_NAME = '_SOURCE_KEY'",
        (table,),
    )
    if cursor.fetchone()[0] == 0:
        return None
    cursor.execute(f"SELECT DISTINCT _SOURCE_KEY, _SOURCE_ETAG FROM RAW.{table}")
    return dict(cursor.fetchall())


def read_files(s3, bucket, files):
    frames = []
    with tempfile.TemporaryDirectory() as tmp:
        for key, etag in files.items():
            path = os.path.join(tmp, "file.parquet")
            s3.download_file(bucket, key, path)
            frame = pd.read_parquet(path)
            frame.columns = [clean(c) for c in frame.columns]
            frame["_SOURCE_KEY"] = key
            frame["_SOURCE_ETAG"] = etag
            frames.append(frame)
    df = pd.concat(frames, ignore_index=True)

    # Decimal precision differs between files, so store decimals as floats;
    # the dbt staging models cast amounts back to fixed decimals.
    for column in df.columns:
        values = df[column].dropna()
        if len(values) and isinstance(values.iloc[0], Decimal):
            df[column] = df[column].astype(float)

    if "EVENT_PROPERTIES" in df.columns:
        df["EVENT_PROPERTIES"] = df["EVENT_PROPERTIES"].map(
            lambda v: json.dumps(v, default=str) if isinstance(v, dict) else v)
    df["_LOADED_AT"] = pd.Timestamp.now(tz="UTC").isoformat()
    return df


def main():
    bucket = os.environ["RAW_BUCKET"]
    s3 = boto3.client("s3")
    conn = snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"],
        role="ACCOUNTADMIN", warehouse="CDEBITE_WH",
        database="CDEBITE", schema="RAW")
    cursor = conn.cursor()

    for table, files in list_files(s3, bucket).items():
        # The Google Sheets are small static datasets, so they are always replaced
        loaded = None if table.startswith("GOOGLE_SHEETS_") else loaded_files(cursor, table)
        full = loaded is None
        pending = files if full else {
            key: etag for key, etag in files.items() if loaded.get(key) != etag
        }

        if not pending:
            print(f"RAW.{table}: no new files")
            continue

        df = read_files(s3, bucket, pending)

        if not full:
            # Remove any earlier copy of these files so a rerun cannot duplicate them
            marks = ", ".join(["%s"] * len(pending))
            cursor.execute(
                f"DELETE FROM RAW.{table} WHERE _SOURCE_KEY IN ({marks})", list(pending))

        write_pandas(conn, df, table, auto_create_table=full,
                     overwrite=full, use_logical_type=True)
        mode = "full load" if full else "incremental"
        print(f"RAW.{table}: {len(df)} rows from {len(pending)} files ({mode})")


if __name__ == "__main__":
    main()
