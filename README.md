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
2. Enforce promo city limits at checkout, and check whether promos bring repeat orders.
3. Track refund reasons by restaurant and courier to reduce repeat problems.

### Promotions

| Measure | Result |
|---|---|
| Margin per delivered order, no promo | EUR 16.42 |
| Margin per delivered order, with a promo | EUR 9.72 to 10.91 |
| Promo orders that break campaign rules | 1,965 of 4,283 (46%) |

The three city-specific codes break the rules on 68% to 86% of orders, against about 3% for the two codes open to all cities (target city is compared with the restaurant's city). The margin gap does not by itself show that promos lose money, as some of those orders might not otherwise have happened. `SAVE20` gives EUR 5 off and `LUNCH10` gives 15%, so campaign names do not match their discounts.

### Delivery

| Measure | Off-peak | Peak |
|---|---|---|
| Orders | 12,265 | 3,235 |
| Average minutes, order to pickup | 22.9 | 22.9 |
| Average minutes, pickup to delivery | 25.1 | 24.7 |
| Took over 45 minutes | 57.0% | 55.7% |
| Cancelled | 7.0% | 7.2% |

Peak hours do not explain delivery times or cancellations. The 45-minute cutoff is our own choice, not a company target.

### Reconciliation

All 15,500 orders reconcile. Each of the 14,402 orders that were not cancelled has one successful payment matching its total, none of the 1,098 cancelled orders has a successful payment, and no refund exceeds its payment.

### App funnel

Each of the five steps has about 15,500 events, so there is almost no drop-off. Real apps do not behave this way, so this is treated as a limitation of the sample data.

## Architecture

```mermaid
flowchart LR
    PG[(Supabase PostgreSQL<br/>6 tables)] --> RAW
    S3SRC[(Source S3<br/>events and GPS pings)] --> RAW
    GS[Google Sheets<br/>4 trackers] --> RAW
    RAW[(S3 raw layer<br/>Parquet)] --> SF[(Snowflake RAW)]
    SF --> STG[dbt staging views]
    STG --> MART[dbt dimensions, facts and marts]
    AF[Apache Airflow in Docker] -. orchestrates .-> RAW
    AF -. orchestrates .-> SF
    AF -. orchestrates .-> STG
```

## Tools and why

| Need | Choice | Reason |
|---|---|---|
| Raw storage | AWS S3, Parquet | Source data is already on AWS; compact, typed format |
| Warehouse | Snowflake | Redshift access was denied on the shared AWS account |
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
dbt/                       staging models, dimensions, facts, marts, tests
terraform/                 S3 raw bucket
terraform/snowflake/       Snowflake database, schemas, analyst role
docs/images/               pipeline screenshots
Dockerfile, docker-compose.yml, requirements.txt
```

## Pipeline

`cdebite_pipeline` runs daily with 2 retries, 2 minutes apart. When a task fails after its retries, the failure is logged and sent to a Discord channel.

1. Extract from PostgreSQL, S3 and Google Sheets.
2. Write Parquet to the S3 raw layer with a load timestamp.
3. Load into Snowflake `CDEBITE.RAW`.
4. `dbt run`, then `dbt test`.

Event files are uploaded only when new or changed. PostgreSQL extraction is incremental: a watermark per table is saved in the raw bucket after a successful upload, with a one-hour overlap, and staging models remove the repeated rows. Sheets and the Snowflake load are full refreshes that overwrite their targets.

![Airflow runs](docs/images/airflow_runs.png)

![Airflow graph](docs/images/airflow_graph.png)

![Discord failure alert](docs/images/discord_alert.png)

## Data quality

- Staging models trim text, standardise casing, lowercase emails and convert amounts to numbers.
- PostgreSQL and S3 records are de-duplicated on their ID, keeping the latest.
- dbt tests check that IDs are unique and not null.

## Data model

| Model | Grain | Purpose |
|---|---|---|
| `dim_customers`, `dim_restaurants`, `dim_couriers`, `dim_date` | one row per entity or date | Shared dimensions |
| `fct_order_margin` | order | Revenue, costs and contribution margin |
| `fct_delivery` | order | Pickup and delivery times, peak hour, cancellation |
| `mart_delivery_performance` | city and local hour | Delays, cancellations, shift coverage |
| `mart_promo_performance` | promo code | Margin and campaign rule breaks |
| `mart_app_funnel` | city and device platform | Sessions at each app step |
| `mart_reconciliation` | order | Payments and refunds checked against orders |

## Margin logic

`commission + delivery fee - discount - refunds - courier cost`

Assumptions:
- Commission is a percentage of the subtotal, using the contract in force on the order date.
- The platform pays for discounts.
- Approved refunds count; pending ones do not.
- Courier cost is the hourly rate from pickup to delivery, plus a bonus in peak hours (12:00-14:00 and 19:00-22:00 Lisbon time). Waiting time is not included.
- Shift times in the spreadsheet are in UTC.

## Setup

Requirements: Docker Desktop, Terraform, AWS CLI credentials (both a default profile and one named `cdebite`), a Snowflake account and a Google service account.

1. Clone the repository.
2. Put the service account key at `secrets/cdebite-service-account.json` and share the four sheets with its email address.
3. Create a `.env` file (never commit it):

```
GOOGLE_APPLICATION_CREDENTIALS=path\to\service-account.json
RAW_BUCKET=your-raw-bucket-name
SNOWFLAKE_ACCOUNT=orgname-accountname
SNOWFLAKE_USER=your-username
SNOWFLAKE_PASSWORD=your-password
ALERT_WEBHOOK_URL=your-discord-webhook-url/slack
```

4. Create the Snowflake objects:

```sql
CREATE WAREHOUSE IF NOT EXISTS CDEBITE_WH WAREHOUSE_SIZE='XSMALL' AUTO_SUSPEND=60;
CREATE DATABASE IF NOT EXISTS CDEBITE;
CREATE SCHEMA IF NOT EXISTS CDEBITE.RAW;
CREATE SCHEMA IF NOT EXISTS CDEBITE.ANALYTICS;
```

5. Update the bucket names in `terraform/main.tf`, create the state bucket, then run `terraform init` and `terraform apply` inside `terraform/`. The `import` block is for an existing bucket; remove it when creating a new one.
6. To manage the Snowflake objects, update the state bucket in `terraform/snowflake/main.tf`, then run from the project root (PowerShell). The `import` blocks expect the objects from step 4.

```powershell
$env:SNOWFLAKE_ORGANIZATION_NAME = "orgname"
$env:SNOWFLAKE_ACCOUNT_NAME = "accountname"
dotenv run -- terraform -chdir=terraform/snowflake init
dotenv run -- terraform -chdir=terraform/snowflake plan
dotenv run -- terraform -chdir=terraform/snowflake apply
```

7. Run `docker compose up --build -d`, open http://localhost:8080 and trigger `cdebite_pipeline`. The compose file mounts AWS credentials from `%USERPROFILE%\.aws` (Windows).

## Limitations and next steps

- Google Sheets and Snowflake loading are full refreshes.
- `order_items` and `couriers` have no `updated_at` column, so only new rows are picked up, not edits. Deleted source rows are not detected.
- Duplicate payment or GPS retries that have different IDs are not yet removed.
- GPS pings are staged but not yet used in a mart.
- Terraform covers the raw bucket and Snowflake objects. AWS IAM and networking are not managed, and the existing warehouse's settings are left unchanged.
- The pipeline still connects as `ACCOUNTADMIN`. The `CDEBITE_ANALYST` role is for read access to the analytics models.
- CI lint checks errors only, not style.
