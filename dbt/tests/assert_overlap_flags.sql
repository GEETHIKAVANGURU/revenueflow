
-- The test passes when it returns zero rows.
-- Independently reconcile duplicate flags against raw source records.

with source_hashes as (

    select
        row_hash,
        count(*) filter (
            where source_sheet = 'Year 2009-2010'
        ) as first_sheet_count,
        count(*) filter (
            where source_sheet = 'Year 2010-2011'
        ) as second_sheet_count

    from {{ source('retail_raw', 'online_retail_lines') }}
    group by row_hash

),

expected as (

    select
        coalesce(
            sum(least(first_sheet_count, second_sheet_count)),
            0
        ) as expected_duplicates
    from source_hashes

),

source_totals as (

    select count(*) as raw_rows
    from {{ source('retail_raw', 'online_retail_lines') }}

),

actual as (

    select
        count(*) as total_rows,

        count(*) filter (
            where is_cross_sheet_duplicate
        ) as flagged_duplicates,

        count(*) filter (
            where is_cross_sheet_duplicate
              and source_sheet <> 'Year 2010-2011'
        ) as incorrectly_flagged

    from {{ ref('int_online_retail_overlap_flags') }}

)

select
    expected.expected_duplicates,
    actual.flagged_duplicates,
    actual.incorrectly_flagged,
    source_totals.raw_rows,
    actual.total_rows

from expected
cross join actual
cross join source_totals

where expected.expected_duplicates <> actual.flagged_duplicates
   or actual.incorrectly_flagged > 0
   or source_totals.raw_rows <> actual.total_rows
