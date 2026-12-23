import os, re, tempfile

import json
import boto3
import pandas as pd
import snowflake.connector
from dotenv import load_dotenv
from snowflake.connector.pandas_tools import write_pandas

load_dotenv()

def clean(col):
    return re.sub(r"\W+", "_", col.strip()).strip("_").upper()

def main():
    bucket = os.environ["RAW_BUCKET"]
    s3 = boto3.client("s3")
    conn = snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"],
        role="ACCOUNTADMIN", warehouse="CDEBITE_WH",
        database="CDEBITE", schema="RAW")

    tables = {}
    pages = s3.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix="raw/")
    for page in pages:
        for obj in page.get("Contents", []):
            key = obj["Key"]
            if key.endswith(".parquet"):
                _, source, name = key.split("/")[:3]
                table = clean(f"{source}_{name.removesuffix('.parquet')}")
                tables.setdefault(table, []).append(key)

    for table, keys in tables.items():
        frames = []
        with tempfile.TemporaryDirectory() as tmp:
            for key in keys:
                path = os.path.join(tmp, "file.parquet")
                s3.download_file(bucket, key, path)
                frames.append(pd.read_parquet(path))
        df = pd.concat(frames, ignore_index=True)
        df.columns = [clean(c) for c in df.columns]
        if "EVENT_PROPERTIES" in df.columns:
            df["EVENT_PROPERTIES"] = df["EVENT_PROPERTIES"].map(
                lambda v: json.dumps(v, default=str) if isinstance(v, dict) else v)
        df["_LOADED_AT"] = pd.Timestamp.now(tz="UTC").isoformat()
        write_pandas(conn, df, table, auto_create_table=True,
                     overwrite=True, use_logical_type=True)
        print(f"RAW.{table}: {len(df)} rows from {len(keys)} files")

if __name__ == "__main__":
    main()