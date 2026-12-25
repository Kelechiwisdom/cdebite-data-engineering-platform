import io
import os
from datetime import datetime, timezone

import boto3
import google.auth
import gspread
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

SHEETS = {  # ID is the part of each sheet URL between /d/ and /edit
    "marketing_campaigns_promos": "1l-ejYfSfJIWyDd7MZ1l4ZaSnkINNXgYAvPiY0GqKbyo",
    "support_refunds_disputes": "1GYKJATOucn87dzGeFO9Eksl9cKyH2DHSLZhXTb59P8o",
    "courier_shifts_incentives": "1bW0XifpuYgN1AeFeksgBG7MO2xggPJ-7V6Y6RMPhCMo",
    "restaurant_commission_contracts": "1eyLy03HGUXdY5OWMG7fyqjyypd08znlhl-6oVwQRFQE",
}

def main():
    creds, _ = google.auth.default(
        scopes=["https://www.googleapis.com/auth/spreadsheets.readonly"])
    client = gspread.authorize(creds)
    s3 = boto3.client("s3")
    bucket = os.environ["RAW_BUCKET"]

    for name, sheet_id in SHEETS.items():
        rows = client.open_by_key(sheet_id).sheet1.get_all_values()
        header = [h if h.strip() and rows[0].count(h) == 1 else f"{h}_{i}"
                  for i, h in enumerate(rows[0])]
        df = pd.DataFrame(rows[1:], columns=header)
        df["_ingested_at"] = datetime.now(timezone.utc).isoformat()
        df["_source"] = name

        buffer = io.BytesIO()
        df.to_parquet(buffer, index=False)
        key = f"raw/google_sheets/{name}/data.parquet"
        s3.put_object(Bucket=bucket, Key=key, Body=buffer.getvalue())
        print(f"{name}: {len(df)} rows -> s3://{bucket}/{key}")

if __name__ == "__main__":
    main()
