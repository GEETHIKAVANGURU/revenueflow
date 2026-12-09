
-- Classify retail transactions without deleting source rows.

with staged as (

    select *
    from {{ ref('stg_online_retail_invoice_lines') }}

),

classified as (

    select
        *,

        case
            when invoice is null then 'unknown'
            when upper(left(invoice, 1)) = 'C'
                then 'cancellation'
            when upper(left(invoice, 1)) = 'A'
                then 'adjustment'
            else 'regular'
        end as invoice_type,

        case
            when upper(stock_code) in ('POST', 'DOT')
                then 'postage'
            when upper(stock_code) in
                ('BANK CHARGES', 'AMAZONFEE', 'C2')
                then 'fee'
            when upper(stock_code) in ('M', 'ADJUST')
                then 'manual'
            when stock_code ~ '^[0-9]{5,6}[A-Za-z]?$'
                then 'merchandise'
            else 'other'
        end as line_type,

        quantity * unit_price as line_amount

    from staged

)

select *
from classified
