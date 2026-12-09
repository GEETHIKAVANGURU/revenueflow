
{{ config(materialized='table', schema='marts') }}

-- One record per known customer.
-- Preserve missing customer IDs in the fact table.
-- Exclude flagged cross-sheet duplicate copies.

with customer_lines as (

    select
        customer_id,
        country,
        invoice,
        invoice_timestamp,
        source_sheet,
        source_row_number,
        batch_id

    from {{ ref('fct_retail_lines') }}

    where customer_id is not null
      and not is_cross_sheet_duplicate

),

customer_summary as (

    select
        customer_id,

        min(invoice_timestamp)::date as first_seen_date,
        max(invoice_timestamp)::date as last_seen_date,

        count(*) as transaction_line_count,
        count(distinct invoice) as distinct_invoice_count,
        count(distinct country) as observed_country_count

    from customer_lines

    group by customer_id

),

ranked_countries as (

    select
        customer_id,
        country,

        row_number() over (
            partition by customer_id
            order by
                (country is not null) desc,
                invoice_timestamp desc nulls last,
                source_sheet,
                source_row_number desc,
                batch_id desc
        ) as rn

    from customer_lines

)

select
    s.customer_id,

    r.country as last_observed_country,

    s.first_seen_date,
    s.last_seen_date,
    s.transaction_line_count,
    s.distinct_invoice_count,
    s.observed_country_count,

    (s.observed_country_count > 1)
        as has_multiple_countries

from customer_summary s

join ranked_countries r
    on s.customer_id = r.customer_id
   and r.rn = 1
