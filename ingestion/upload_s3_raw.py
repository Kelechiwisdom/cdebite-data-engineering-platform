import io
import os
from datetime import datetime, timezone
from pathlib import Path

import boto3
import pyarrow as pa
import pyarrow.parquet as pq
from botocore.exceptions import ClientError
from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parents[1]


def already_loaded(s3, bucket, key, size):
    try:
        head = s3.head_object(Bucket=bucket, Key=key)
    except ClientError as error:
        if error.response["Error"]["Code"] == "404":
            return False
        raise
    return head["Metadata"].get("source_size") == size


def main():
    bucket = os.environ["RAW_BUCKET"]
    s3 = boto3.client("s3")
    base = ROOT / "data" / "raw"

    for entity in ["app_events", "driver_gps_pings"]:
        uploaded = skipped = 0
        for path in sorted((base / entity).rglob("*.parquet")):
            key = f"raw/s3/{entity}/{path.relative_to(base / entity).as_posix()}"
            size = str(path.stat().st_size)

            if already_loaded(s3, bucket, key, size):
                skipped += 1
                continue

            table = pq.ParquetFile(path).read()
            loaded_at = datetime.now(timezone.utc).isoformat()
            table = table.append_column(
                "_cdebite_loaded_at", pa.array([loaded_at] * table.num_rows)
            )
            buffer = io.BytesIO()
            pq.write_table(table, buffer)
            s3.put_object(
                Bucket=bucket,
                Key=key,
                Body=buffer.getvalue(),
                Metadata={"source_size": size},
            )
            uploaded += 1

        print(f"{entity}: {uploaded} uploaded, {skipped} skipped")


if __name__ == "__main__":
    main()
