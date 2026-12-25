import json

import boto3
import psycopg

AWS_PROFILE = "cdebite"
AWS_REGION = "eu-central-1"

PARAMETER_NAME = "/production/supabase/database/credentials"


def get_database_credentials():

    session = boto3.Session(
        profile_name=AWS_PROFILE,
        region_name=AWS_REGION
    )

    ssm = session.client("ssm")

    response = ssm.get_parameter(
        Name=PARAMETER_NAME,
        WithDecryption=True
    )

    raw_value = response["Parameter"]["Value"].strip()

    # Support a PostgreSQL connection URL
    if raw_value.startswith(("postgresql://", "postgres://")):
        return raw_value

    # Support JSON-formatted credentials
    try:
        return json.loads(raw_value)
    except json.JSONDecodeError:
        raise ValueError(
            "Unsupported credential format. Expected JSON or a PostgreSQL URL."
        ) from None


def connect_to_postgres(credentials):

    if isinstance(credentials, str):
        return psycopg.connect(
            credentials,
            sslmode="require",
            connect_timeout=10
        )

    if not isinstance(credentials, dict):
        raise ValueError("Unsupported credential structure")

    # Support a connection URL stored inside JSON
    for key in ("url", "database_url", "connection_string", "uri"):
        if credentials.get(key):
            return psycopg.connect(
                credentials[key],
                sslmode="require",
                connect_timeout=10
            )

    def get_value(*names):
        for name in names:
            if credentials.get(name) is not None:
                return credentials[name]
        return None

    host = get_value("host", "hostname", "db_host")
    database = get_value(
        "dbname",
        "database",
        "database_name",
        "db_name",
        "db"
    )
    user = get_value("user", "username", "db_user")
    password = get_value("password", "db_password")
    port = get_value("port", "db_port") or 5432

    if not all([host, database, user, password]):
        raise ValueError(
            "Required database connection fields are missing"
        )

    return psycopg.connect(
        host=host,
        port=port,
        dbname=database,
        user=user,
        password=password,
        sslmode="require",
        connect_timeout=10
    )


def main():

    print("Retrieving PostgreSQL connection configuration...")

    credentials = get_database_credentials()

    print("Connecting to PostgreSQL...")

    try:
        with connect_to_postgres(credentials) as conn:

            print("PostgreSQL connection successful!")

            with conn.cursor() as cursor:

                cursor.execute("""
                    SELECT
                        table_schema,
                        table_name,
                        table_type
                    FROM information_schema.tables
                    WHERE table_schema NOT IN (
                        'pg_catalog',
                        'information_schema'
                    )
                    ORDER BY table_schema, table_name;
                """)

                tables = cursor.fetchall()

                print("\nAvailable PostgreSQL tables:")

                if not tables:
                    print("No accessible tables or views found.")
                else:
                    for schema, table_name, table_type in tables:
                        print(f"{schema}.{table_name} ({table_type})")


    except psycopg.Error as error:
        # Avoid printing connection credentials
        print(
            f"Database connection/query failed: "
            f"{type(error).__name__}"
        )


if __name__ == "__main__":
    main()
