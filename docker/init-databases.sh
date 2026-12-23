#!/bin/sh
set -eu

: "${POSTGRES_DWH_USER:?POSTGRES_DWH_USER is required}"
: "${POSTGRES_DWH_PASSWORD:?POSTGRES_DWH_PASSWORD is required}"
: "${AIRFLOW_DB_PASSWORD:?AIRFLOW_DB_PASSWORD is required}"
: "${METABASE_DB_PASSWORD:?METABASE_DB_PASSWORD is required}"

psql \
  --username "$POSTGRES_USER" \
  --dbname "${POSTGRES_DB:-$POSTGRES_USER}" \
  --set=ON_ERROR_STOP=1 \
  --set=dwh_user="$POSTGRES_DWH_USER" \
  --set=dwh_password="$POSTGRES_DWH_PASSWORD" \
  --set=airflow_password="$AIRFLOW_DB_PASSWORD" \
  --set=metabase_password="$METABASE_DB_PASSWORD" \
  --file=/opt/init-databases.sql
