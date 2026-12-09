
-- Compare independent source calculations against
-- transaction facts and daily reporting.
-- This test must return zero rows.

with expected as (
    select
        invoice_timestamp::date as invoice_date,
        count(*) as expected_lines,

        coalesce(sum(
            case
                when invoice_type = 'regular'
                 and line_type = 'merchandise'
                 and quantity > 0
                 and unit_price > 0
                then quantity * unit_price
                else 0
            end
        ), 0) as expected_gross,

        coalesce(sum(
            case
                when invoice_type = 'cancellation'
                 and line_type = 'merchandise'
                 and quantity < 0
                 and unit_price > 0
                then quantity * unit_price
                else 0
            end
        ), 0) as expected_cancellations

    from {{ ref('int_online_retail_overlap_flags') }}
    where not is_cross_sheet_duplicate
    group by 1
),

fact as (
    select
        invoice_date,
        count(*) as fact_lines,
        sum(gross_sales_amount) as fact_gross,
        sum(cancellation_amount) as fact_cancellations,
        sum(net_merchandise_amount) as fact_net

    from {{ ref('fct_retail_lines') }}
    where not is_cross_sheet_duplicate
    group by 1
),

daily as (
    select *
    from {{ ref('mart_daily_revenue') }}
)

select
    coalesce(
        e.invoice_date,
        f.invoice_date,
        d.invoice_date
    ) as invoice_date

from expected e
full outer join fact f
    on e.invoice_date = f.invoice_date
full outer join daily d
    on d.invoice_date =
       coalesce(e.invoice_date, f.invoice_date)

where e.invoice_date is null
   or f.invoice_date is null
   or d.invoice_date is null
   or e.expected_lines is distinct from f.fact_lines
   or e.expected_lines is distinct from d.transaction_lines
   or e.expected_gross is distinct from f.fact_gross
   or e.expected_gross is distinct from d.gross_sales
   or e.expected_cancellations is distinct from f.fact_cancellations
   or e.expected_cancellations is distinct from d.cancellations
   or (e.expected_gross + e.expected_cancellations)
      is distinct from f.fact_net
   or (e.expected_gross + e.expected_cancellations)
      is distinct from d.net_revenue
