
-- One staging row per source transaction.
-- Preserve all records, including returns and missing customers.

with source as (

    select *
    from {{ source('retail_raw', 'online_retail_lines') }}

),

cleaned as (

    select
        batch_id,
        source_sheet,
        source_row_number,
        row_hash,

        nullif(btrim(invoice), '') as invoice,
        nullif(btrim(stock_code), '') as stock_code,
        nullif(btrim(description), '') as description,

        case
            when btrim(quantity) ~
                '^[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?$'
            then btrim(quantity)::numeric
            else null
        end as quantity,

        case
            when btrim(price) ~
                '^[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?$'
            then btrim(price)::numeric
            else null
        end as unit_price,

        nullif(btrim(invoice_date), '')::timestamp
            as invoice_timestamp,

        nullif(btrim(customer_id), '') as customer_id,
        nullif(btrim(country), '') as country

    from source

)

select *
from cleaned
