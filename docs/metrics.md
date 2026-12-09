

\# RevenueFlow — Revenue Metrics and Data Quality



\## Dataset

\- Source: UCI Online Retail II

\- Raw records: 1,067,371

\- Transaction dates: 604

\- Period: 2009-12-01 to 2011-12-09

\- All original records remain preserved.



\## Cross-Sheet Duplication



The two source sheets overlap from December 1–9, 2010.



\- Matching record patterns: 22,202

\- Potential duplicate copies: 22,523

\- Potential duplicated gross merchandise sales: 408,522.49

\- Signed duplicated merchandise cancellations: -6,863.05

\- Potential net merchandise overstatement: 401,659.44



These amounts are in source currency units.



Deduplication policy:

1\. Preserve every original source record.

2\. Flag matching copies in the second sheet.

3\. Retain repeated records within the same sheet.

4\. Exclude flagged cross-sheet copies from proposed reporting metrics.

5\. Preserve full lineage for auditing.



The exclusion rule is provisional until the source-overlap

assumption is accepted.



\## Proposed Revenue Definitions



Gross Merchandise Sales:

Positive-quantity, positive-price regular merchandise,

excluding flagged cross-sheet copies.



Merchandise Cancellations:

Signed amounts from negative-quantity cancellation

merchandise lines, excluding flagged cross-sheet copies.



Net Merchandise Transaction Value:

Gross merchandise sales plus signed merchandise cancellations.



Zero-Value Corrections:

Negative-quantity regular merchandise with zero price.

Preserve for operational analysis; exclude from revenue.



Non-Merchandise:

Postage, fees, and manual entries are reported separately.



Exceptions:

Unusual cancellations, adjustments, and invalid financial

values require separate reporting and investigation.



\## Known Findings



\- 3,420 negative-quantity regular merchandise lines

&#x20; have zero unit prices.

\- 2,660 of those lines have missing descriptions.

\- Cancellation C496350 contains a positive-quantity

&#x20; manual entry and is excluded from merchandise revenue.

\- The source currency and final accounting treatment

&#x20; require independent confirmation.



## Validation

Verified on 2026-12-08 against the full load (1,067,371 rows, 604 dates):

- 28 Python tests pass (`pytest`; integration tests use the separate `revenueflow_test` database).
- 14 dbt data tests pass and 2 data-quality warnings are reported (`dbt test`).
- Original raw records remain unchanged; staging row counts reconcile with raw.
- `assert_source_lineage_loaded_once` fails if any source row is loaded by more than one batch.
- Cross-sheet duplicate flags reconcile with the independently calculated overlap count.
- `assert_raw_to_mart_reconciliation` recomputes gross sales, cancellations and net revenue
  directly from raw text, without reading any dbt model, and matches the fact table and daily mart.
- `assert_metric_contract_baseline` pins the headline figures below. Any change to a revenue
  rule, the overlap rule or the source data fails the build until the baseline is updated on purpose.

| Metric | Baseline |
|---|---|
| Source lines | 1,067,371 |
| Reporting days | 604 |
| Flagged cross-sheet copies | 22,523 |
| Zero-value merchandise lines | 2,575 |
| Gross merchandise sales | 19,639,096.95 |
| Merchandise cancellations | -714,713.69 |
| Net merchandise transaction value | 18,924,383.26 |

Open data-quality warnings (do not fail the build):

- `warn_unclassified_merchandise_codes`: 4 stock codes (15056BL, 79323LP, 79323GR, 72024HC)
  look like merchandise but have a two-letter suffix, so the current rule classifies them as
  `other`. They hold 60,688.02 of positive sales and -4,942.65 of cancellations that are
  excluded from the figures above. A rule change is proposed but not yet applied.
- `warn_case_variant_stock_codes`: 171 merchandise codes appear in more than one letter case
  (for example 85123a and 85123A). Totals are unaffected, but product-level rankings and
  `dim_products` split those products across rows.

These tests establish the current validation baseline;
they do not constitute complete financial certification.


## Non-Merchandise Cancellation Exclusions

**Verified: December 8, 2026**

RevenueFlow reports provisional merchandise-only financial metrics.

The historical dataset contains 1,301 non-duplicate cancellation-invoice lines classified as non-merchandise, with a combined signed transaction value of -750,589.97 source monetary units.

| Classification | Lines | Signed Value |
|---|---:|---:|
| Manual adjustments (negative quantity) | 565 | -425,001.77 |
| Other non-merchandise | 398 | -32,419.96 |
| Postage | 231 | -15,262.02 |
| Fees | 106 | -278,279.79 |
| Manual adjustments (positive quantity) | 1 | 373.57 |
| **Total** | **1,301** | **-750,589.97** |

These transactions are excluded from gross merchandise sales,
merchandise cancellations, and net merchandise transaction value
under the current reporting policy.

Their accounting meaning has not been independently established.
They must not automatically be treated as merchandise refunds
or additional revenue reductions.

The provisional net merchandise transaction value remains
18,924,383.26 source monetary units.


### Zero-Value Correction Reconciliation

**Verified: December 8, 2026**

The original historical dataset contains 3,420 regular
merchandise lines with negative quantity and zero unit price.

- Original qualifying records: 3,420
- Flagged cross-sheet copies: 64
- Classified zero-value corrections: 3,356
- Unexplained discrepancy: 0

The difference is entirely explained by classification
precedence: cross-sheet duplicates are categorized before
zero-value corrections.

All original source records remain preserved. The 64
flagged copies are excluded from provisional reporting
under the documented overlap policy.

These records have zero merchandise transaction value,
so the classification difference does not change the
reported financial totals.
