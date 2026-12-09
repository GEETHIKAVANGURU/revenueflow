
-- RevenueFlow Milestone 2
-- Raw ingestion tables and batch tracking

CREATE TABLE IF NOT EXISTS ops.ingestion_batches (
    batch_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_name TEXT NOT NULL,
    partition_date DATE NOT NULL,
    file_sha256 TEXT NOT NULL,
    row_count INTEGER,
    rejected_count INTEGER,
    status TEXT NOT NULL
        CHECK (status IN ('running', 'succeeded', 'failed')),
    error_message TEXT,
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at TIMESTAMPTZ
);

-- Prevent the same successful source batch from being loaded twice.
CREATE UNIQUE INDEX IF NOT EXISTS ux_batches_one_success
ON ops.ingestion_batches (
    source_name,
    partition_date,
    file_sha256
)
WHERE status = 'succeeded';

-- Preserve rejected records for investigation.
CREATE TABLE IF NOT EXISTS ops.rejected_rows (
    batch_id BIGINT NOT NULL
        REFERENCES ops.ingestion_batches(batch_id),
    source_sheet TEXT,
    source_row_number INTEGER,
    reason TEXT NOT NULL,
    payload JSONB NOT NULL
);

-- Preserve original source records without business transformations.
CREATE TABLE IF NOT EXISTS raw.online_retail_lines (
    batch_id BIGINT NOT NULL
        REFERENCES ops.ingestion_batches(batch_id),
    source_sheet TEXT NOT NULL,
    source_row_number INTEGER NOT NULL,
    invoice TEXT,
    stock_code TEXT,
    description TEXT,
    quantity TEXT,
    invoice_date TEXT,
    price TEXT,
    customer_id TEXT,
    country TEXT,
    row_hash TEXT NOT NULL,
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    PRIMARY KEY (
        batch_id,
        source_sheet,
        source_row_number
    )
);
