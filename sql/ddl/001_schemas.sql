-- Idempotent: safe to run on every `revenueflow db-init`.
-- Ownership boundary: Python owns `raw` and `ops`. dbt creates and owns everything
-- downstream (staging, intermediate, marts), so those schemas are NOT created here.

create schema if not exists raw;
comment on schema raw is
    'Append-only copies of source data as text, plus load metadata. Written only by Python ingestion.';

create schema if not exists ops;
comment on schema ops is
    'Pipeline bookkeeping: ingestion batches, run history, rejected records. Written only by Python.';
