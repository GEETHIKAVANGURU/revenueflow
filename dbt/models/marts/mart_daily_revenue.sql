
{{ config(materialized='table', schema='marts') }}

-- Daily retail revenue reporting.
-- Exclude flagged cross-sheet duplicates.
-- Preserve the provisional merchandise revenue rules.

with transactions as (

    select *
    from {{ ref('fct_retail_lines') }}
    where not is_cross_sheet_duplicate

),

daily_summary as (

    select
        invoice_date,

        count(*) as transaction_lines,

        count(distinct invoice) as distinct_invoices,

        count(distinct customer_id) as active_known_customers,

        count(*) filter (
            where revenue_category = 'gross_sale'
        ) as gross_sale_lines,

        count(*) filter (
            where revenue_category = 'cancellation'
        ) as cancellation_lines,

        count(*) filter (
            where revenue_category = 'zero_value_merchandise'
        ) as zero_value_merchandise_lines,

        sum(gross_sales_amount) as gross_sales,

        sum(cancellation_amount) as cancellations,

        sum(net_merchandise_amount) as net_revenue

    from transactions
    group by invoice_date

)

select
    *,
    case
        when gross_sales > 0
        then round(
            abs(cancellations) / gross_sales * 100,
            2
        )
        else null
    end as cancellation_value_pct

from daily_summary
