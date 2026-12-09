# Architecture

```mermaid
flowchart LR
    subgraph Source
        UCI[UCI Online Retail II<br/>xlsx in zip, CC BY 4.0]
    end
    subgraph Python["Python (owns raw + ops)"]
        ACQ[acquire<br/>download + SHA-256 pin]
        CONV[convert<br/>xlsx to text Parquet<br/>header contract + lineage]
        REPLAY[replay<br/>split by invoice date<br/>into daily batches]
        ING[ingest<br/>validate, COPY,<br/>batch ledger, quarantine]
    end
    subgraph PG["PostgreSQL 16"]
        RAW[(raw)]
        OPS[(ops)]
        STG[(staging)]
        INT[(intermediate)]
        MARTS[(marts)]
    end
    subgraph dbt["dbt (owns staging to marts)"]
        T[models + tests<br/>incremental facts]
    end
    BI[Streamlit dashboard<br/>reads marts only]
    GHA[GitHub Actions<br/>PR CI on fixtures<br/>nightly full run]

    UCI --> ACQ --> CONV --> REPLAY --> ING
    ING --> RAW
    ING --> OPS
    RAW --> T --> STG --> INT --> MARTS
    MARTS --> BI
    GHA -.runs.-> ACQ
    GHA -.runs.-> T
```

## Layer contracts

| Layer | Owner | Contents | Rule |
|---|---|---|---|
| landing (files) | Python | One Parquet file, every column text, plus `source_sheet` and `source_row_number` | Faithful copy; no business logic |
| `raw` | Python | Landing rows plus `batch_id`, `row_hash`, `loaded_at` | Append-only; never updated |
| `ops` | Python | Batch ledger, rejected rows, pipeline runs | The pipeline's own audit trail |
| `staging` | dbt | One view per source table: typed, renamed, flagged | 1:1 with raw; no joins |
| `intermediate` | dbt | Classification, deduplication, return handling | Reusable building blocks |
| `marts` | dbt | Star schema plus metric tables | The only layer BI may read |

## Status
Milestone 1 implements `acquire`, `convert`, `profile`, and `db-init`. Everything else is designed but not built.
