-- Independent raw-to-mart reconciliation. Returns zero rows when it passes.
--
-- Unlike assert_revenue_reconciliation, this test does not read any dbt
-- model to compute its expected values. It parses raw text itself and
-- removes cross-sheet copies with hash-group arithmetic instead of the
-- row-level window logic in int_online_retail_overlap_flags:
-- rows that share a row_hash have identical source values, so the number
-- of copies to exclude per hash is least(first_sheet_count, second_sheet_count).
-- The revenue rules below restate docs/metrics.md on purpose. If a model
-- changes them, this test fails until the contract is changed deliberately.

with raw_lines as (

    select
        row_hash,
        source_sheet,
        upper(left(btrim(invoice), 1)) as invoice_prefix,
        btrim(stock_code) as stock_code,
        btrim(quantity)::numeric as quantity,
        btrim(price)::numeric as unit_price
    from {{ source('retail_raw', 'online_retail_lines') }}

),

per_hash as (

    select
        row_hash,
        count(*) as copies,
        least(
            count(*) filter (where source_sheet = 'Year 2009-2010'),
            count(*) filter (where source_sheet = 'Year 2010-2011')
        ) as excluded_copies,
        -- Identical source values within a hash, so any one row represents it.
        min(invoice_prefix) as invoice_prefix,
        min(stock_code) as stock_code,
        min(quantity) as quantity,
        min(unit_price) as unit_price
    from raw_lines
    group by row_hash

),

expected as (

    select
        sum(copies) as raw_lines,
        sum(excluded_copies) as excluded_copies,
        coalesce(sum(
            case
                when invoice_prefix not in ('C', 'A')
                 and stock_code ~ '^[0-9]{5,6}[A-Za-z]?$'
                 and quantity > 0 and unit_price > 0
                then (copies - excluded_copies) * quantity * unit_price
            end
        ), 0) as gross_sales,
        coalesce(sum(
            case
                when invoice_prefix = 'C'
                 and stock_code ~ '^[0-9]{5,6}[A-Za-z]?$'
                 and quantity < 0 and unit_price > 0
                then (copies - excluded_copies) * quantity * unit_price
            end
        ), 0) as cancellations
    from per_hash

),

fact as (

    select
        count(*) as fact_lines,
        count(*) filter (where is_cross_sheet_duplicate) as flagged_copies,
        sum(gross_sales_amount) as gross_sales,
        sum(cancellation_amount) as cancellations,
        sum(net_merchandise_amount) as net_revenue
    from {{ ref('fct_retail_lines') }}

),

daily as (

    select
        sum(gross_sales) as gross_sales,
        sum(cancellations) as cancellations,
        sum(net_revenue) as net_revenue
    from {{ ref('mart_daily_revenue') }}

)

select
    e.raw_lines, f.fact_lines,
    e.excluded_copies, f.flagged_copies,
    e.gross_sales as expected_gross, f.gross_sales as fact_gross, d.gross_sales as daily_gross,
    e.cancellations as expected_cancellations, f.cancellations as fact_cancellations,
    d.cancellations as daily_cancellations,
    f.net_revenue as fact_net, d.net_revenue as daily_net
from expected e
cross join fact f
cross join daily d
where e.raw_lines <> f.fact_lines
   or e.excluded_copies <> f.flagged_copies
   or e.gross_sales <> f.gross_sales
   or e.gross_sales <> d.gross_sales
   or e.cancellations <> f.cancellations
   or e.cancellations <> d.cancellations
   or e.gross_sales + e.cancellations <> f.net_revenue
   or e.gross_sales + e.cancellations <> d.net_revenue
