-- Regression guard for the reported headline metrics. Returns zero rows when it passes.
--
-- These values were verified on 2026-12-08 against the full historical load
-- (1,067,371 source rows, 604 dates) under the provisional rules in docs/metrics.md.
-- A change to any revenue rule, the overlap rule or the source data makes this
-- test fail. That is intended: update these numbers in the same commit as the
-- rule change, and record the before/after effect in docs/metrics.md.

with actual as (

    select
        count(*) as source_lines,
        count(distinct invoice_date) as reporting_days,
        count(*) filter (where is_cross_sheet_duplicate) as flagged_copies,
        count(*) filter (where revenue_category = 'zero_value_merchandise')
            as zero_value_merchandise_lines,
        sum(gross_sales_amount) as gross_sales,
        sum(cancellation_amount) as cancellations,
        sum(net_merchandise_amount) as net_revenue
    from {{ ref('fct_retail_lines') }}

),

expected as (

    select
        1067371 as source_lines,
        604 as reporting_days,
        22523 as flagged_copies,
        2575 as zero_value_merchandise_lines,
        19639096.95::numeric as gross_sales,
        -714713.69::numeric as cancellations,
        18924383.26::numeric as net_revenue

)

select a.*, 'actual' as side from actual a
cross join expected e
where a.source_lines is distinct from e.source_lines
   or a.reporting_days is distinct from e.reporting_days
   or a.flagged_copies is distinct from e.flagged_copies
   or a.zero_value_merchandise_lines is distinct from e.zero_value_merchandise_lines
   or a.gross_sales is distinct from e.gross_sales
   or a.cancellations is distinct from e.cancellations
   or a.net_revenue is distinct from e.net_revenue
