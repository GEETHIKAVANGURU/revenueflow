# Milestones

Each milestone ends with something that runs, a test that proves it, and an entry in `docs/decisions/`.

| # | Milestone | Done when |
|---|---|---|
| 1 | **Foundation and data acquisition** | Postgres runs in Docker; `make data` downloads, verifies, converts, and profiles the real file; CI is green; ADR 0001 has real evidence |
| 2 | **Raw ingestion** | Daily batch replay; transactional COPY into `raw`; batch ledger; quarantine; re-running a batch inserts 0 rows (tested) |
| 3 | **dbt staging + source tests** | `dbt build` green; typed staging view; source freshness; tests on every accepted value and key |
| 4 | **Dimensional model** | Star schema; incremental fact with lookback window; reconciliation test (raw net amount = fact net amount); metric definitions written |
| 5 | **Pipeline and failure handling** | One `revenueflow pipeline run` command; run ledger in `ops`; failure-injection tests; nightly GitHub Actions run on the full dataset |
| 6 | **Dashboard** | Streamlit app in Docker, reading `marts` only, through a read-only DB role |
| 7 | **Results and documentation** | `docs/results.md` generated from `ops` + dbt `run_results.json`; architecture diagram; 5-minute demo script |

Stretch goals, only after 7: dbt snapshot SCD2 for products, Dagster orchestration, a Power BI version against the same marts.
