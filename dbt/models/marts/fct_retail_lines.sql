
{{ config(materialized='table', schema='marts') }}

-- RevenueFlow transaction fact table.
-- Preserve source lineage and exclude cross-sheet
-- duplicate copies from reporting amounts.

with source as (

    select *
    from {{ ref('int_online_retail_overlap_flags') }}

),

classified as (

    select
        batch_id,
        source_sheet,
        source_row_number,
        row_hash,

        invoice,
        stock_code,
        description,
        customer_id,
        country,

        invoice_timestamp,
        invoice_timestamp::date as invoice_date,

        quantity,
        unit_price,
        line_amount,

        invoice_type,
        line_type,
        is_cross_sheet_duplicate,

        case
            when is_cross_sheet_duplicate
                then 'cross_sheet_duplicate'

            when invoice_type = 'regular'
                and line_type = 'merchandise'
                and quantity > 0
                and unit_price = 0
                then 'zero_value_merchandise'

            when invoice_type = 'regular'
                and line_type = 'merchandise'
                and quantity > 0
                and unit_price > 0
                then 'gross_sale'

            when invoice_type = 'cancellation'
                and line_type = 'merchandise'
                and quantity < 0
                and unit_price > 0
                then 'cancellation'

            when invoice_type = 'regular'
                and line_type = 'merchandise'
                and quantity < 0
                and unit_price = 0
                then 'zero_value_correction'

            when line_type <> 'merchandise'
                then 'non_merchandise'

            else 'requires_review'
        end as revenue_category,

        case
            when not is_cross_sheet_duplicate
                and invoice_type = 'regular'
                and line_type = 'merchandise'
                and quantity > 0
                and unit_price > 0
            then line_amount
            else 0::numeric
        end as gross_sales_amount,

        case
            when not is_cross_sheet_duplicate
                and invoice_type = 'cancellation'
                and line_type = 'merchandise'
                and quantity < 0
                and unit_price > 0
            then line_amount
            else 0::numeric
        end as cancellation_amount

    from source

)

select
    *,
    gross_sales_amount + cancellation_amount
        as net_merchandise_amount

from classified
