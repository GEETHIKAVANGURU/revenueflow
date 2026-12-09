
-- Identify cross-sheet duplicate copies.
-- Preserve every original record and source lineage.

with classified as (

    select *
    from {{ ref('int_online_retail_classified') }}

),

ranked as (

    select
        *,

        count(*) filter (
            where source_sheet = 'Year 2009-2010'
        ) over (
            partition by row_hash
        ) as first_sheet_count,

        row_number() over (
            partition by row_hash, source_sheet
            order by source_row_number, batch_id
        ) as source_occurrence_number

    from classified

)

select
    *,

    (
        source_sheet = 'Year 2010-2011'
        and source_occurrence_number <= first_sheet_count
    ) as is_cross_sheet_duplicate

from ranked
