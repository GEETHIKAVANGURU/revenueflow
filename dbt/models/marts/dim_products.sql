
{{ config(materialized='table', schema='marts') }}

-- One row per merchandise stock code.
-- Ignore cross-sheet duplicate copies.
-- Choose the latest available non-null description.

with products as (

    select
        stock_code,
        description,
        invoice_timestamp,
        source_sheet,
        source_row_number,
        batch_id

    from {{ ref('fct_retail_lines') }}

    where stock_code is not null
      and line_type = 'merchandise'
      and not is_cross_sheet_duplicate

),

ranked as (

    select
        *,
        row_number() over (
            partition by stock_code
            order by
                (description is not null) desc,
                invoice_timestamp desc nulls last,
                source_sheet,
                source_row_number desc,
                batch_id desc
        ) as rn

    from products

),

summary as (

    select
        stock_code,
        min(invoice_timestamp)::date as first_seen_date,
        max(invoice_timestamp)::date as last_seen_date,
        count(*) as source_line_count

    from products
    group by stock_code

)

select
    s.stock_code,
    r.description as product_description,
    s.first_seen_date,
    s.last_seen_date,
    s.source_line_count

from summary s

join ranked r
    on s.stock_code = r.stock_code
   and r.rn = 1
