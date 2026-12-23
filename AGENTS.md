# Shared repository instructions

## Project

Andalucía Drought Monitor is a data platform and decision dashboard for drought
and agricultural resilience in Andalusia. The main flow is:

1. Airflow schedules ingestion from REDIAM, RIA/IFAPA and, when configured,
   MAPA SiAR.
2. PostgreSQL 16 with PostGIS stores the source and modeled data.
3. dbt transforms data through `raw`, `staging`, `intermediate` and `marts`.
4. FastAPI serves dashboard and GIS endpoints; React/TypeScript renders the UI.

The current dashboard is `dashboard-api` + `dashboard-frontend`. The old Reflex
dashboard under `docker/dashboard` is deprecated.

## Repository map

- `scripts/`: ingestion and PostGIS loading helpers.
- `airflow_workspace/dags/`: daily and monthly Airflow DAGs.
- `dbt_project/models/`: staging, intermediate and mart models.
- `dashboard-api/app/`: FastAPI endpoints and data shaping.
- `dashboard-api/tests/`: API/data logic unit tests.
- `dashboard-frontend/src/`: React application, components and API services.
- `docker/`: development/production Compose files and database initialization.
- `.github/workflows/ci.yml`: frontend, Python and dbt checks.

## Change conventions

### Ingestion and orchestration

- Keep ingestion logic in callable functions so Airflow and CLI entry points
  can share it. Daily DAGs pass the Airflow logical date (`{{ ds }}`) as the
  partition date.
- Use `requests` for HTTP and Polars for tabular data. The GIS polygon loader
  intentionally uses GeoPandas for spatial transformations.
- Keep loads idempotent. Use `replace_partition_with_polars` for atomic
  delete-and-insert partition replacement; an empty response must not erase
  existing data. Propagate source/server errors instead of treating them as
  successful empty loads.
- SiAR daily ingestion is optional and requires `SIAR_API_KEY`; do not make
  the rest of the daily pipeline depend on that optional token.
- Store source observations in `raw`; put type normalization and business
  transformations in dbt.

### dbt and data

- Use `snake_case` for schemas, models and columns, and explicit data types.
- Keep model SQL readable with CTEs and a dbt `config` block.
- Use `stg_` names in `staging`; use `dim_` and `fact_` names in `marts`.
- Preserve units and metric definitions. Precipitation is in mm, stored water
  in hm³, and daily water deficit is ET0 minus precipitation; it is not SPI.
- Do not label provisional or proxy indicators as observed/official values.

### API and dashboard

- FastAPI is in `dashboard-api`; use its existing route and response patterns.
- The frontend is strict TypeScript. Keep API/data shaping in service modules
  and presentation in components.
- User-facing dashboard text is Spanish. Keep severity labels consistent
  (`normal`, `warning`, `emergency`, `critical`) across cards, maps and tables.
- Use the API as the source of truth. If fallback data is necessary, make its
  provisional or unavailable status clear; do not present mocks as live data.

### Secrets and deployment

- Never commit `.env`, credentials or tokens. `.env.example` contains local
  development values; replace them with unique secrets for production.
- Production Compose requires database passwords. Database init scripts run
  only for a new Postgres volume; changing credentials for an existing volume
  requires rotating the database roles as well.
- Production frontend is a static Nginx image; development Compose uses the
  Vite development target. The Carto key is embedded in the client bundle and
  must be treated as a public client key, not as a server secret.

## Validation

Run the smallest relevant checks:

```bash
# Frontend type-check and production bundle
cd dashboard-frontend && npm ci && npm run build

# API and ingestion tests
python -m pytest -q dashboard-api/tests scripts/tests

# dbt project parse (does not connect to Postgres)
cd dbt_project && dbt parse --profiles-dir . --target docker

# Compose configuration
docker compose -f docker/docker-compose.yml config -q
```

The frontend build currently emits a non-blocking large-chunk warning. Do not
silence it by raising the warning threshold unless the bundle is intentionally
reviewed.
