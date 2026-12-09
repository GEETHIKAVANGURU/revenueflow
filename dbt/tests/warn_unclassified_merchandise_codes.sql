{{ config(severity='warn') }}

-- Data-quality warning, not a build failure. Each row is a stock code that looks
-- like merchandise (five or six digits plus up to two letters) but is classified
-- as 'other', so its sales are excluded from gross merchandise sales.
-- Known on 2026-12-08: 15056BL, 79323LP, 79323GR, 72024HC.

select
    upper(stock_code) as stock_code,
    count(*) as lines,
    sum(line_amount) filter (
        where invoice_type = 'regular' and quantity > 0 and unit_price > 0
    ) as excluded_positive_sales,
    sum(line_amount) filter (
        where invoice_type = 'cancellation' and quantity < 0 and unit_price > 0
    ) as excluded_cancellations
from {{ ref('fct_retail_lines') }}
where line_type = 'other'
  and not is_cross_sheet_duplicate
  and stock_code ~ '^[0-9]{5,6}[A-Za-z]{0,2}$'
group by 1
