import io, os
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
    files = list((ROOT / "data" / "raw" / "postgres").glob("*.parquet"))
    if not files:
        raise SystemExit("No PostgreSQL Parquet files found")

    for path in files:
        df = pd.read_parquet(path)
        df["_ingested_at"] = datetime.now(timezone.utc).isoformat()
        buffer = io.BytesIO()
        df.to_parquet(buffer, index=False)
        key = f"raw/postgres/{path.name}"
        s3.put_object(Bucket=bucket, Key=key, Body=buffer.getvalue())
        print(f"{key}: {len(df)} rows")

if __name__ == "__main__":
    main()