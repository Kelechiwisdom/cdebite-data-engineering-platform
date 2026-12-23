import boto3


# AWS configuration
AWS_PROFILE = "cdebite"
AWS_REGION = "eu-central-1"

# S3 configuration
BUCKET_NAME = "cde-capstone-project"

DATASETS = {
    "app_events": "cdebite/app_events/",
    "driver_gps_pings": "cdebite/driver_gps_pings/"
}


def create_s3_client():

    # Use our existing AWS CLI profile
    session = boto3.Session(
        profile_name=AWS_PROFILE,
        region_name=AWS_REGION
    )

    return session.client("s3")


def list_parquet_files(s3_client, prefix):

    parquet_files = []

    paginator = s3_client.get_paginator("list_objects_v2")

    pages = paginator.paginate(
        Bucket=BUCKET_NAME,
        Prefix=prefix
    )

    for page in pages:

        for obj in page.get("Contents", []):

            file_key = obj["Key"]

            if file_key.endswith(".parquet"):
                parquet_files.append(file_key)

    return parquet_files


def main():

    print("Connecting to CDEBite S3...")

    s3_client = create_s3_client()

    for dataset_name, prefix in DATASETS.items():

        print(f"\nDataset: {dataset_name}")

        files = list_parquet_files(
            s3_client,
            prefix
        )

        print(f"Parquet files discovered: {len(files)}")

        # Display only the first five file paths
        for file_key in files[:5]:
            print(file_key)


if __name__ == "__main__":
    main()