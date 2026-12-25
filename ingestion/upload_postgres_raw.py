import io
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import boto3
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parents[1]


def main():
    bucket = os.environ["RAW_BUCKET"]
    s3 = boto3.client("s3")
    files = sorted((ROOT / "data" / "raw" / "postgres").glob("*.parquet"))
    if not files:
        print("No new PostgreSQL rows to upload")

    for path in files:
        table = path.stem
        df = pd.read_parquet(path)
        now = datetime.now(timezone.utc)
        df["_ingested_at"] = now.isoformat()

        buffer = io.BytesIO()
        df.to_parquet(buffer, index=False)
        key = f"raw/postgres/{table}/{now:%Y%m%dT%H%M%SZ}.parquet"
        s3.put_object(Bucket=bucket, Key=key, Body=buffer.getvalue())

        # Save the watermark only after the data is safely uploaded
        column = next(
            (c for c in ("updated_at", "created_at") if c in df.columns), None
        )
        if column:
            latest = pd.to_datetime(df[column], utc=True).max()
            if pd.notna(latest):
                s3.put_object(
                    Bucket=bucket,
                    Key=f"raw/_state/postgres/{table}.json",
                    Body=json.dumps({"watermark": latest.isoformat()}),
                )

        path.unlink()
        print(f"{key}: {len(df)} rows")


if __name__ == "__main__":
    main()
