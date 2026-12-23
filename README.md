# cdebite-data-engineering-platform
End-to-end AWS Data Engineering Platform for CDEBite using Python, S3, Redshift, dbt, Apache Airflow, Docker, Terraform and GitHub Actions.

## Key finding
Only 19% of delivered orders (2,355 of 12,402) fall within a recorded courier shift.
Contribution margin is €182,781 counting recorded courier costs only. If unmatched
orders cost the same on average (about €6.53), it would be about €117,000.
Recommendation: record every courier shift automatically.

## Margin calculation
Commission + delivery fee - discount - refunds - courier cost

## Assumptions
- The platform pays for discounts.
- Peak hours are 12:00-14:00 and 19:00-22:00, Lisbon time.
- Courier cost covers only pickup to delivery, so it understates the true cost.
- Pending refund tickets are not counted; approved ones are.
- Courier shift times in the sheet are in UTC.

## Current limitations
- Loading into Snowflake is a full refresh, not incremental.

## Configuration
Settings are read from a local .env file, which is not committed.