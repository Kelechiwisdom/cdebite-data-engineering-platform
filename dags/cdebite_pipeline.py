import json
import logging
import os
from datetime import datetime, timedelta
from urllib.request import Request, urlopen

from airflow import DAG
from airflow.operators.bash import BashOperator

PYTHON = "/home/airflow/pipeline/bin/python"
DBT = "/home/airflow/pipeline/bin/dbt"
DBT_ARGS = "--project-dir dbt --profiles-dir dbt"


def send_alert(message):
    url = os.environ.get("ALERT_WEBHOOK_URL")
    if not url:
        logging.warning("ALERT_WEBHOOK_URL is not set, no alert sent")
        return
    request = Request(
        url,
        data=json.dumps({"text": message}).encode(),
        headers={"Content-Type": "application/json", "User-Agent": "cdebite-airflow"},
    )
    urlopen(request, timeout=10)


def alert_on_failure(context):
    instance = context["task_instance"]
    message = f"CDEBite pipeline failed: task {instance.task_id}, run {context['run_id']}"
    logging.error(message)
    send_alert(message)


with DAG(
    dag_id="cdebite_pipeline",
    start_date=datetime(2026, 12, 1),
    schedule="@daily",
    catchup=False,
    max_active_runs=1,
    default_args={
        "retries": 2,
        "retry_delay": timedelta(minutes=2),
        "on_failure_callback": alert_on_failure,
    },
):
    def task(task_id, command):
        return BashOperator(task_id=task_id, bash_command=f"cd /opt/project && {command}")

    extract_postgres = task("extract_postgres", f"{PYTHON} ingestion/postgres/extract_postgres.py")
    upload_postgres = task("upload_postgres", f"{PYTHON} ingestion/upload_postgres_raw.py")
    extract_s3 = task("extract_s3", f"{PYTHON} ingestion/s3/download_s3.py")
    upload_s3 = task("upload_s3", f"{PYTHON} ingestion/upload_s3_raw.py")
    sheets = task("extract_sheets", f"{PYTHON} ingestion/google_sheets/sheets_to_raw.py")
    load = task("load_to_snowflake", f"{PYTHON} ingestion/load_to_snowflake.py")
    dbt_run = task("dbt_run", f"{DBT} run {DBT_ARGS}")
    dbt_test = task("dbt_test", f"{DBT} test {DBT_ARGS}")

    extract_postgres >> upload_postgres
    extract_s3 >> upload_s3
    [upload_postgres, upload_s3, sheets] >> load >> dbt_run >> dbt_test
