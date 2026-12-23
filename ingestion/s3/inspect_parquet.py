from pathlib import Path
from collections import defaultdict, Counter
import pyarrow.parquet as pq


# Identify the project directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Location of our downloaded files
DATA_DIR = PROJECT_ROOT / "data" / "sample"


def inspect_parquet(filename):

    file_path = DATA_DIR / filename

    print(f"\nInspecting: {filename}")

    # Open the Parquet file
    parquet_file = pq.ParquetFile(file_path)

    # Display number of records
    print(f"Number of rows: {parquet_file.metadata.num_rows}")

    # Display number of columns
    print(f"Number of columns: {parquet_file.metadata.num_columns}")

    # Display column names and data types
    print("\nSchema:")
    print(parquet_file.schema_arrow)

    # Read the Parquet data
    table = parquet_file.read()

    # Check for missing values
    print("\nMissing Values:")

    for column_name in table.column_names:

        column = table.column(column_name)

        missing_count = column.null_count

        print(f"{column_name}: {missing_count}")
        
    # Check for duplicate identifiers
    print("\nDuplicate ID Check:")

    if filename == "app_events.parquet":
        id_column = "event_id"

    elif filename == "driver_gps_pings.parquet":
        id_column = "ping_id"

    else:
        return

    # Extract the identifiers
    ids = table.column(id_column).to_pylist()

    # Count repeated identifiers
    duplicate_count = len(ids) - len(set(ids))

    print(f"Identifier column: {id_column}")
    print(f"Total records: {len(ids)}")
    print(f"Duplicate IDs: {duplicate_count}")

    # Investigate duplicate GPS identifiers
    if filename == "driver_gps_pings.parquet":

        print("\nGPS Duplicate Investigation:")

        # Convert the table into Python dictionaries
        records = table.to_pylist()

        # Group records by ping_id
        grouped_records = defaultdict(list)

        for record in records:
            grouped_records[record["ping_id"]].append(record)

        # Keep only identifiers appearing multiple times
        duplicate_groups = {
            ping_id: rows
            for ping_id, rows in grouped_records.items()
            if len(rows) > 1
        }

        identical_groups = 0
        conflicting_groups = 0

        # Compare records sharing the same ping_id
        for rows in duplicate_groups.values():

            first_record = rows[0]

            if all(row == first_record for row in rows[1:]):
                identical_groups += 1

            else:
                conflicting_groups += 1

        print(f"Repeated ID groups: {len(duplicate_groups)}")
        print(f"Identical record groups: {identical_groups}")
        print(f"Conflicting record groups: {conflicting_groups}")

            # Identify which fields differ
        print("\nFields With Conflicting Values:")

        field_conflicts = Counter()

        for rows in duplicate_groups.values():

            for column_name in table.column_names:

                values = [row[column_name] for row in rows]

                if any(value != values[0] for value in values[1:]):
                    field_conflicts[column_name] += 1

        for column_name, count in field_conflicts.most_common():

            print(f"{column_name}: {count} conflicting groups")

        # Validate GPS measurements
        print("\nGPS Data Validation:")

        validation_results = {
            "Invalid latitude": 0,
            "Invalid longitude": 0,
            "Negative speed": 0,
            "Negative accuracy": 0,
            "Invalid battery percentage": 0,
            "Invalid heading": 0
        }

        for record in records:

            if not -90 <= record["latitude"] <= 90:
                validation_results["Invalid latitude"] += 1

            if not -180 <= record["longitude"] <= 180:
                validation_results["Invalid longitude"] += 1

            if record["speed_kmh"] < 0:
                validation_results["Negative speed"] += 1

            if record["accuracy_m"] < 0:
                validation_results["Negative accuracy"] += 1

            if not 0 <= record["battery_pct"] <= 100:
                validation_results["Invalid battery percentage"] += 1

            if not 0 <= record["heading_deg"] <= 360:
                validation_results["Invalid heading"] += 1

        for check, count in validation_results.items():
            print(f"{check}: {count}")   

# Inspect both datasets
inspect_parquet("app_events.parquet")
inspect_parquet("driver_gps_pings.parquet")