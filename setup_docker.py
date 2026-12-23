"""Run once from the project root. Creates the Docker and Airflow files."""
from pathlib import Path

FILES = {}

FILES["requirements.txt"] = """\
boto3
pandas
pyarrow
psycopg2-binary
python-dotenv[cli]
google-auth
gspread
snowflake-connector-python[pandas]
dbt-snowflake
"""

FILES["Dockerfile"] = """\
FROM apache/airflow:2.10.5-python3.11

COPY requirements.txt /tmp/requirements.txt
RUN python -m venv /home/airflow/pipeline \\
    && /home/airflow/pipeline/bin/pip install --no-cache-dir -r /tmp/requirements.txt

COPY --chown=airflow:0 ingestion /opt/project/ingestion
COPY --chown=airflow:0 dbt /opt/project/dbt
COPY --chown=airflow:0 dags /opt/airflow/dags
"""

FILES[".dockerignore"] = """\
.git
.venv
.env
secrets
data
terraform
dbt/target
dbt/logs
**/__pycache__
"""

FILES["docker-compose.yml"] = """\
services:
  airflow:
    build: .
    command: standalone
    env_file: .env
    environment:
      GOOGLE_APPLICATION_CREDENTIALS: /opt/project/secrets/cdebite-service-account.json
      AWS_DEFAULT_REGION: eu-central-1
      PYTHONPATH: /opt/project
      AIRFLOW__CORE__LOAD_EXAMPLES: "false"
    ports:
      - "8080:8080"
    volumes:
      - ./secrets:/opt/project/secrets:ro
      - ./data:/opt/project/data
      - ${USERPROFILE}/.aws:/home/airflow/.aws:ro
"""

for name, text in FILES.items():
    Path(name).write_text(text, encoding="utf-8", newline="\n")
    print("created", name)