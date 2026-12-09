{{ config(severity='warn') }}

-- Data-quality warning, not a build failure. Each row is a merchandise stock code
-- that appears in more than one letter case (for example 85123a and 85123A).
-- dim_products and product rankings group by the raw code, so one product can
-- be split across several rows.

select
    upper(stock_code) as normalized_stock_code,
    count(distinct stock_code) as case_variants,
    sum(net_merchandise_amount) as net_revenue
from {{ ref('fct_retail_lines') }}
where line_type = 'merchandise'
  and not is_cross_sheet_duplicate
group by 1
having count(distinct stock_code) > 1
