FROM apache/airflow:2.10.5-python3.11

COPY requirements.txt /tmp/requirements.txt
RUN python -m venv /home/airflow/pipeline \
    && /home/airflow/pipeline/bin/pip install --no-cache-dir -r /tmp/requirements.txt

COPY --chown=airflow:0 ingestion /opt/project/ingestion
COPY --chown=airflow:0 dbt /opt/project/dbt
COPY --chown=airflow:0 dags /opt/airflow/dags
