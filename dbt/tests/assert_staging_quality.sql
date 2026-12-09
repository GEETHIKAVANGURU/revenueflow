
-- This test passes only when it returns zero rows.

with source_counts as (
    select count(*) as source_rows
    from {{ source('retail_raw', 'online_retail_lines') }}
),

staging_counts as (
    select
        count(*) as staging_rows,
        count(*) filter (
            where quantity is null
               or unit_price is null
               or invoice_timestamp is null
        ) as invalid_conversions
    from {{ ref('stg_online_retail_invoice_lines') }}
),

duplicate_keys as (
    select count(*) as duplicate_groups
    from (
        select
            batch_id,
            source_sheet,
            source_row_number
        from {{ ref('stg_online_retail_invoice_lines') }}
        group by 1, 2, 3
        having count(*) > 1
    ) duplicates
)

select *
from source_counts
cross join staging_counts
cross join duplicate_keys
where source_rows <> staging_rows
   or invalid_conversions > 0
   or duplicate_groups > 0
