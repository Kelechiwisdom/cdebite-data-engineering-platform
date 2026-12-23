from pathlib import Path

from s3_ingestion import (
    BUCKET_NAME,
    DATASETS,
    create_s3_client,
    list_parquet_files
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"


def download_dataset(s3_client, dataset_name, prefix):

    print(f"\nProcessing dataset: {dataset_name}")

    files = sorted(list_parquet_files(s3_client, prefix))

    print(f"Files discovered: {len(files)}")

    downloaded = 0
    skipped = 0

    for file_key in files:

        relative_path = Path(
            file_key.removeprefix("cdebite/")
        )

        local_path = RAW_DATA_DIR / relative_path

        local_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        # Check source file size
        metadata = s3_client.head_object(
            Bucket=BUCKET_NAME,
            Key=file_key
        )

        expected_size = metadata["ContentLength"]

        # Skip complete existing files
        if (
            local_path.exists()
            and local_path.stat().st_size == expected_size
        ):
            print(f"SKIPPED: {file_key}")
            skipped += 1
            continue

        print(f"DOWNLOADING: {file_key}")

        temporary_path = local_path.with_suffix(
            local_path.suffix + ".download"
        )

        s3_client.download_file(
            BUCKET_NAME,
            file_key,
            str(temporary_path)
        )

        # Verify downloaded file size
        if temporary_path.stat().st_size != expected_size:
            raise ValueError(
                f"Incomplete download: {file_key}"
            )

        temporary_path.replace(local_path)

        downloaded += 1

    print(f"\nDataset completed: {dataset_name}")
    print(f"Downloaded: {downloaded}")
    print(f"Skipped: {skipped}")
    print(f"Total processed: {downloaded + skipped}")


def main():

    print("Starting CDEBite S3 ingestion...")

    s3_client = create_s3_client()

    for dataset_name, prefix in DATASETS.items():

        download_dataset(
            s3_client,
            dataset_name,
            prefix
        )

    print("\nAll S3 datasets processed successfully!")


if __name__ == "__main__":
    main()