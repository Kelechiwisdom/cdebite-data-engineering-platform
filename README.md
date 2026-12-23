# CDEBite Unified Data Platform

A data platform for CDEBite, an on-demand food delivery company in Portugal (Lisbon, Porto, Braga, Coimbra). It brings transactional, event and spreadsheet data into one warehouse to answer the question leadership could not: **what do we earn on each order?**

## Key findings

| Measure (15,500 orders, 12,402 delivered) | EUR |
|---|---|
| Commission revenue | 184,753 |
| Delivery fees | 43,267 |
| Discounts | 20,863 |
| Refunds | 9,006 |
| Recorded courier cost | 15,370 |
| **Contribution margin (recorded costs only)** | **182,781** |

**The margin is overstated.** Only 19% of delivered orders (2,355 of 12,402) fall within a recorded courier shift. If the other orders cost the same on average (about EUR 6.53), margin would be about **EUR 117,000**. This is an estimate.

### Recommendations
1. Record every courier shift automatically instead of in a spreadsheet.
2. Review discounts, the largest cost in the table, to see which promo codes bring repeat orders.
3. Track refund reasons by restaurant and courier to reduce repeat problems.

## Architecture

```mermaid
flowchart LR
    PG[(Supabase PostgreSQL<br/>6 tables)] --> RAW
    S3SRC[(Source S3<br/>events and GPS pings)] --> RAW
    GS[Google Sheets<br/>4 trackers] --> RAW
    RAW[(S3 raw layer<br/>Parquet)] --> SF[(Snowflake RAW)]
    SF --> STG[dbt staging views]
    STG --> MART[fct_order_margin]
    AF[Apache Airflow in Docker] -. orchestrates .-> RAW
    AF -. orchestrates .-> SF
    AF -. orchestrates .-> STG
```

## Tools and why

| Need | Choice | Reason |
|---|---|---|
| Raw storage | AWS S3, Parquet | Source data is already on AWS; compact, typed format |
| Warehouse | Snowflake (XSMALL, auto-suspend) | Redshift access was denied on the shared AWS account |
| Transformation and tests | dbt | SQL models with built-in data tests |
| Orchestration | Apache Airflow | Required by the brief; retries and task dependencies |
| Packaging | Docker | Same environment on any machine |
| CI/CD | GitHub Actions, Docker Hub | Lint, then build and push the image |
| Infrastructure | Terraform, state in S3 | Repeatable provisioning |

## Project structure

```
.github/workflows/ci.yml   CI/CD pipeline
dags/                      Airflow DAG
ingestion/                 extraction, upload and Snowflake load scripts
dbt/                       staging models, margin mart, tests
terraform/                 raw bucket configuration
docs/images/               pipeline screenshots
Dockerfile, docker-compose.yml, requirements.txt
```

## Pipeline

`cdebite_pipeline` runs daily with 2 retries, 2 minutes apart. Failures are written to the Airflow log.

1. Extract from PostgreSQL, S3 and Google Sheets.
2. Write Parquet to the S3 raw layer with a load timestamp.
3. Load into Snowflake `CDEBITE.RAW`.
4. `dbt run`, then `dbt test`.

Reruns overwrite the same files and tables, so they do not create duplicate rows.

![Airflow runs](docs/images/airflow_runs.png)

![Airflow graph](docs/images/airflow_graph.png)

## Data quality

- Staging models trim text, standardise casing, lowercase emails and convert amounts to numbers.
- PostgreSQL and S3 records are de-duplicated on their ID, keeping the latest.
- dbt tests check that IDs are unique and not null.

## Margin logic

`commission + delivery fee - discount - refunds - courier cost`

Assumptions:
- Commission is a percentage of the subtotal, using the contract in force on the order date.
- The platform pays for discounts.
- Approved refunds count; pending ones do not.
- Courier cost is the hourly rate from pickup to delivery, plus a bonus in peak hours (12:00-14:00 and 19:00-22:00 Lisbon time). Waiting time is not included.
- Shift times in the spreadsheet are in UTC.

## Setup

Requirements: Docker Desktop, Terraform, an AWS CLI profile named `cdebite`, a Snowflake account and a Google service account.

1. Clone the repository.
2. Put the service account key at `secrets/cdebite-service-account.json` and share the four sheets with its email address.
3. Create a `.env` file (never commit it):

```
GOOGLE_APPLICATION_CREDENTIALS=path\to\service-account.json
RAW_BUCKET=your-raw-bucket-name
SNOWFLAKE_ACCOUNT=orgname-accountname
SNOWFLAKE_USER=your-username
SNOWFLAKE_PASSWORD=your-password
```

4. Create the Snowflake objects:

```sql
CREATE WAREHOUSE IF NOT EXISTS CDEBITE_WH WAREHOUSE_SIZE='XSMALL' AUTO_SUSPEND=60;
CREATE DATABASE IF NOT EXISTS CDEBITE;
CREATE SCHEMA IF NOT EXISTS CDEBITE.RAW;
CREATE SCHEMA IF NOT EXISTS CDEBITE.ANALYTICS;
```

5. Update the bucket names in `terraform/main.tf`, create the state bucket, then run `terraform init` and `terraform apply` inside `terraform/`. The `import` block is for an existing bucket; remove it when creating a new one.
6. Run `docker compose up --build -d`, open http://localhost:8080 and trigger `cdebite_pipeline`. The compose file mounts AWS credentials from `%USERPROFILE%\.aws` (Windows).

## Limitations and next steps

- Loading is a full refresh, not incremental.
- Duplicate payment or GPS retries that have different IDs are not yet removed.
- Only order margin is modelled. Delivery delays, marketing and funnel analysis are next, using the staged data.
- Terraform covers the raw bucket only. IAM, Snowflake objects and networking are not yet managed.
- Failure alerts are log entries only; no email or chat notification.
- CI lint checks errors only, not style.
- The pipeline uses the Snowflake `ACCOUNTADMIN` role; a least-privilege role should replace it.
