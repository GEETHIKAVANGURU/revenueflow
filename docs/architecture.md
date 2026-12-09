
# RevenueFlow — System Architecture

RevenueFlow is an end-to-end analytics engineering project that transforms historical retail transactions into validated reporting models and an interactive business intelligence dashboard.

**Implementation status:** Working local pipeline, PostgreSQL database, dbt transformations, Streamlit dashboard, and passing GitHub Actions CI.

**Scope:** Historical analytics using UCI Online Retail II (2009–2011). This is not a live retail system or a publicly deployed SaaS platform.

## 1. Architecture Diagram

```mermaid
flowchart TB
    SRC["UCI Online Retail II<br/>Historical Excel worksheets"]

    subgraph PY["Python Data Engineering"]
        A["Acquire and verify<br/>SHA-256 checksum"]
        B["Convert and profile<br/>Parquet + source lineage"]
        C["Daily replay and ingestion<br/>Validation + quarantine"]
        A --> B --> C
    end

    subgraph DB["PostgreSQL 16"]
        RAW[("Raw transaction records")]
        OPS[("Operational audit tables")]
    end

    subgraph TRANSFORM["dbt Analytics Layer"]
        STG["Staging<br/>Typed and standardized records"]
        INT["Intermediate<br/>Classification + overlap flags"]
        MART["Reporting marts<br/>Facts + dimensions + aggregates"]
        STG --> INT --> MART
    end

    BI["Streamlit Dashboard<br/>Revenue + Product + Country<br/>Customer + Data Quality"]

    SCHED["Windows Task Scheduler<br/>Local pipeline scheduling"]

    CI["GitHub Actions<br/>Ruff + Python tests<br/>PostgreSQL integration tests"]

    SRC --> A
    C --> RAW
    C --> OPS
    RAW --> STG
    MART --> BI

    SCHED -.-> C
    CI -.-> C
    CI -.-> RAW
```

## 2. Layer Contracts

| Layer | Technology / Owner | Responsibility |
|---|---|---|
| Data source | UCI Online Retail II | Historical retail transaction records |
| Landing | Python / Parquet | Preserve source fields, sheet identity, and row lineage |
| Raw | Python / PostgreSQL | Store transaction records and ingestion identifiers |
| Operations | Python / PostgreSQL | Track batches, pipeline runs, and rejected records |
| Staging | dbt | Standardize types and source fields |
| Intermediate | dbt | Classify transactions and identify potential cross-sheet copies |
| Marts | dbt / PostgreSQL | Build facts, dimensions, and reporting aggregates |
| Dashboard | Streamlit | Display business metrics using reporting marts |
| Validation | Pytest, dbt tests, Ruff | Check pipeline behavior, data quality, and code standards |
| CI | GitHub Actions | Run automated checks with an isolated test database |

## 3. Data Processing

1. Acquire and verify the original dataset.
2. Convert source worksheets into a Parquet landing dataset.
3. Preserve original sheet and row information.
4. Process historical transactions using daily ingestion batches.
5. Record ingestion results and quarantine invalid records.
6. Build standardized and classified dbt models.
7. Identify potential duplicated records across overlapping source sheets.
8. Calculate provisional merchandise reporting metrics.
9. Serve reporting marts through the Streamlit dashboard.

The pipeline is designed for repeat-safe ingestion and traceable source records.

## 4. Financial Reporting Controls

RevenueFlow applies documented provisional business rules.

- Gross merchandise sales include qualifying positive-value merchandise transactions.
- Merchandise cancellations are reported as signed negative amounts.
- Net merchandise transaction value is calculated from gross sales and qualifying cancellations.
- Potential cross-sheet copies are retained in raw data but excluded from provisional reporting calculations.
- Non-merchandise adjustments are handled separately from merchandise metrics.

The financial classification is not a certified accounting treatment.

For detailed rules, exceptions, reconciliation results, and baseline metrics, see [Metric Definitions](metrics.md).

## 5. Validation and Reliability

Implemented controls include:

- Automated Python unit and integration tests.
- Separate PostgreSQL integration-test database.
- dbt data-quality and reconciliation tests.
- Cross-sheet duplicate reconciliation checks.
- Financial metric regression checks.
- Ruff lint and formatting checks.
- GitHub Actions continuous integration.

GitHub Actions CI has passed on the published repository.

## 6. Implementation Status

### Implemented

- Python acquisition, conversion, profiling, and ingestion.
- PostgreSQL raw and operational storage.
- Batch-based processing and ingestion audit information.
- dbt staging, intermediate, and reporting models.
- Data-quality and provisional financial reporting controls.
- Streamlit analytics dashboard.
- Local pipeline scheduling.
- GitHub repository with passing CI.

### Future Enhancements

- Cloud-hosted deployment.
- Publicly accessible demonstration environment.
- Automated cloud deployment and monitoring.
- Improved dashboard navigation and presentation.
- Expanded business analytics.
- Additional financial rule validation.

These are planned enhancements, not claims about currently deployed functionality.

## 7. Project Documentation

- [README](../README.md)
- [Metric Definitions](metrics.md)
- [Schema](schema.md)
- [Milestones](milestones.md)
- [Architecture Decisions](decisions/)
