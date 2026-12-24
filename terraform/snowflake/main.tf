terraform {
  required_providers {
    snowflake = {
      source  = "snowflakedb/snowflake"
      version = "~> 2.0"
    }
  }

  backend "s3" {
    bucket       = "cdebite-raw-kelechi-2026-tfstate"
    key          = "cdebite/snowflake.tfstate"
    region       = "eu-central-1"
    use_lockfile = true
  }
}

provider "snowflake" {
  role = "ACCOUNTADMIN"
}

import {
  to = snowflake_warehouse.cdebite
  id = "\"CDEBITE_WH\""
}

import {
  to = snowflake_database.cdebite
  id = "\"CDEBITE\""
}

import {
  to = snowflake_schema.raw
  id = "\"CDEBITE\".\"RAW\""
}

import {
  to = snowflake_schema.analytics
  id = "\"CDEBITE\".\"ANALYTICS\""
}

resource "snowflake_warehouse" "cdebite" {
  name = "CDEBITE_WH"

  lifecycle {
    ignore_changes  = all
    prevent_destroy = true
  }
}

resource "snowflake_database" "cdebite" {
  name = "CDEBITE"

  lifecycle {
    prevent_destroy = true
  }
}

resource "snowflake_schema" "raw" {
  database            = snowflake_database.cdebite.name
  name                = "RAW"
  is_transient        = "false"
  with_managed_access = "false"

  lifecycle {
    prevent_destroy = true
  }
}

resource "snowflake_schema" "analytics" {
  database            = snowflake_database.cdebite.name
  name                = "ANALYTICS"
  is_transient        = "false"
  with_managed_access = "false"

  lifecycle {
    prevent_destroy = true
  }
}

resource "snowflake_account_role" "analyst" {
  name    = "CDEBITE_ANALYST"
  comment = "Read access to analytics models"
}

resource "snowflake_grant_privileges_to_account_role" "warehouse" {
  account_role_name = snowflake_account_role.analyst.name
  privileges        = ["USAGE"]
  on_account_object {
    object_type = "WAREHOUSE"
    object_name = snowflake_warehouse.cdebite.name
  }
}

resource "snowflake_grant_privileges_to_account_role" "database" {
  account_role_name = snowflake_account_role.analyst.name
  privileges        = ["USAGE"]
  on_account_object {
    object_type = "DATABASE"
    object_name = snowflake_database.cdebite.name
  }
}

resource "snowflake_grant_privileges_to_account_role" "schema" {
  account_role_name = snowflake_account_role.analyst.name
  privileges        = ["USAGE"]
  on_schema {
    schema_name = "\"${snowflake_database.cdebite.name}\".\"${snowflake_schema.analytics.name}\""
  }
}

resource "snowflake_grant_privileges_to_account_role" "read_existing" {
  for_each          = toset(["TABLES", "VIEWS"])
  account_role_name = snowflake_account_role.analyst.name
  privileges        = ["SELECT"]
  on_schema_object {
    all {
      object_type_plural = each.key
      in_schema          = "\"${snowflake_database.cdebite.name}\".\"${snowflake_schema.analytics.name}\""
    }
  }
}

resource "snowflake_grant_privileges_to_account_role" "read_future" {
  for_each          = toset(["TABLES", "VIEWS"])
  account_role_name = snowflake_account_role.analyst.name
  privileges        = ["SELECT"]
  on_schema_object {
    future {
      object_type_plural = each.key
      in_schema          = "\"${snowflake_database.cdebite.name}\".\"${snowflake_schema.analytics.name}\""
    }
  }
}