# Target database schema (design, not yet implemented beyond `raw`/`ops` schemas)

Column lists for staging and marts are provisional. Profiling results (Milestone 1) may change them.

## ops (Milestone 2)

```sql
create table ops.ingestion_batches (
    batch_id        bigint generated always as identity primary key,
    source_name     text        not null,            -- 'online_retail_ii'
    partition_date  date        not null,            -- business date being loaded
    file_sha256     text        not null,
    row_count       integer,
    rejected_count  integer,
    status          text        not null check (status in ('running', 'succeeded', 'failed')),
    error_message   text,
    started_at      timestamptz not null default now(),
    finished_at     timestamptz
);
-- Idempotency: the same file for the same date can succeed at most once.
create unique index ux_batches_one_success
    on ops.ingestion_batches (source_name, partition_date, file_sha256)
    where status = 'succeeded';

create table ops.rejected_rows (
    batch_id          bigint not null references ops.ingestion_batches,
    source_sheet      text,
    source_row_number integer,
    reason            text   not null,
    payload           jsonb  not null
);
```

## raw (Milestone 2)

```sql
create table raw.online_retail_lines (
    batch_id          bigint      not null references ops.ingestion_batches,
    source_sheet      text        not null,
    source_row_number integer     not null,
    invoice           text,
    stock_code        text,
    description       text,
    quantity          text,
    invoice_date      text,
    price             text,
    customer_id       text,
    country           text,
    row_hash          text        not null,   -- sha256 of the 8 source columns
    loaded_at         timestamptz not null default now(),
    primary key (batch_id, source_sheet, source_row_number)
);
```

Everything is `text` on purpose. Raw must accept anything the source sends. Typing happens in staging, where a bad value turns into a failing test you can see.

## staging (dbt, Milestone 3)
`stg_online_retail__invoice_lines`: one row per raw row. Adds typed columns, `invoice_type` (sale / cancellation / adjustment / unknown), `line_type` (merchandise / postage / fee / manual / other), and `line_amount = quantity * unit_price`.

## marts (dbt, Milestone 4)

| Model | Grain | Notes |
|---|---|---|
| `dim_date` | one row per calendar day | generated with a date spine |
| `dim_customer` | one row per customer ID, plus one "unknown" member | handles missing `Customer ID` without dropping revenue |
| `dim_product` | one row per stock code (SCD2 snapshot is a stretch goal) | descriptions change over time |
| `dim_country` | one row per country | |
| `fct_invoice_lines` | one row per source invoice line | incremental; **the surrogate key is an open design question** |
| `fct_daily_revenue` | day x country | gross sales, returns, net revenue, orders, active customers |
| `mart_customer_cohorts` | cohort month x months since first purchase | retention |

Metric definitions (gross vs net revenue, what counts as a return, whether postage is revenue) go in `docs/metrics.md` before any of them are built.
