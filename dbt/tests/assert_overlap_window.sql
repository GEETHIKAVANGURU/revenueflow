
-- RevenueFlow cross-sheet overlap regression test.
-- Passes when zero invalid flagged records are found.

select
    row_hash,
    source_sheet,
    source_row_number,
    invoice_timestamp

from {{ ref('int_online_retail_overlap_flags') }}

where is_cross_sheet_duplicate
  and (
      invoice_timestamp is null
      or invoice_timestamp::date
          not between date '2010-12-01'
                      and date '2010-12-09'
      or source_sheet is distinct from 'Year 2010-2011'
  )
