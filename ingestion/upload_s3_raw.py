import os
from pathlib import Path

import boto3
from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parents[1]

def main():
    bucket = os.environ["RAW_BUCKET"]
    s3 = boto3.client("s3")
    base = ROOT / "data" / "raw"
    for entity in ["app_events", "driver_gps_pings"]:
        files = sorted((base / entity).rglob("*.parquet"))
        for path in files:
            key = f"raw/s3/{entity}/{path.relative_to(base / entity).as_posix()}"
            s3.upload_file(str(path), bucket, key)
        print(f"{entity}: {len(files)} files uploaded")

if __name__ == "__main__":
    main()