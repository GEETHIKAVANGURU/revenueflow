-- Replay guard. Returns zero rows when it passes.
-- Each source row (sheet + row number) must be loaded by exactly one batch.
-- Ingestion skips a day only when the same date AND file checksum already
-- succeeded, so regenerating the parquet file with different bytes would load
-- every day again under new batch ids. The staging key check includes batch_id
-- and would not notice; this test does.

select
    source_sheet,
    source_row_number,
    count(*) as copies,
    count(distinct batch_id) as batches
from {{ source('retail_raw', 'online_retail_lines') }}
group by source_sheet, source_row_number
having count(*) > 1
