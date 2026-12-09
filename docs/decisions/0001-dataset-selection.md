# ADR 0001: Dataset selection

- **Status:** proposed. It becomes accepted once the Evidence section is filled in from your own profiling run.
- **Date:** 2026-11-18

## Context
RevenueFlow needs real transactional data with genuine revenue-relevant defects, a licence that permits a public portfolio, and a download that a CI runner can do without credentials.

## Criteria (weighted)
| Criterion | Weight | Why |
|---|---|---|
| Real, not synthetic, defects | High | Synthetic defects prove only that you can find what you planted |
| Revenue semantics (returns, cancellations, fees) | High | The project is about revenue, not generic sales counts |
| Licence permits public use and redistribution of samples | High | Portfolio is public |
| Credential-free, stable download | High | CI and reviewers must be able to reproduce it |
| Time span long enough to replay as daily batches | Medium | Needed for incremental processing |
| Multiple entities for dimensional modeling | Medium | Can be derived if not given |
| Not overused in portfolios | Low | Execution matters more than novelty |

## Options considered
1. **UCI Online Retail II**: a real UK online retailer, 1,067,371 rows covering 2009-12-01 to 2011-12-09, CC BY 4.0, one Excel file with two sheets.
2. **Olist Brazilian E-Commerce (Kaggle)**: about 100k orders across 8+ related tables, CC BY-NC-SA 4.0, needs a Kaggle login or API token.
3. **Fully synthetic SaaS subscriptions**: total control, but no real defects.

## Decision
Option 1, with Option 2 as the fallback if profiling shows Option 1 is too thin.

## Consequences
- Dimensions have to be *derived* from a single flat table. This is harder than being handed them, and a better interview story.
- There is no line ID in the source, so the fact table's key must be designed.
- Data ends in 2011, so "freshness" is simulated by replaying dates. Say so openly.

## Evidence (YOU fill this in from docs/profiling_report.md)
- Row count observed:
- Cancellation / adjustment invoices observed:
- Missing Customer ID share:
- Non-product stock codes observed:
- Duplicates within and across sheets:
- Anything that surprised you:
