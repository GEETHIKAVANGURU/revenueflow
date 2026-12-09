# RevenueFlow — Analytics Engineering Case Study

## The Problem

Retail transaction data often contains inconsistent records, cancellations, missing customer information, and overlapping source files. Simply creating dashboards from this data can produce misleading financial metrics.

RevenueFlow was developed to demonstrate how historical retail transactions can be transformed into traceable, tested, and decision-ready analytics.

## The Solution

I built an end-to-end analytics engineering pipeline using **Python, PostgreSQL, dbt, and Streamlit**.

The system acquires and validates source data, converts Excel worksheets into a Parquet landing dataset, ingests transactions into PostgreSQL, applies documented business rules through dbt models, and serves interactive analytics through a Streamlit dashboard.

Automated Python tests, dbt reconciliation checks, and GitHub Actions CI support reliability.

## Dataset and Scale

- **1,067,371** historical transaction records
- **604** reporting dates
- Source: UCI Online Retail II
- Period: December 2009–December 2011

## Key Engineering Challenge: Financial Data Quality

During analysis, I investigated overlapping source worksheets and identified **22,523 potential cross-sheet copies**.

Under the project's provisional reporting policy, excluding these flagged records prevents a potential **401,659.44** overstatement of net merchandise transaction value.

The system preserves original records for traceability rather than deleting them.

Additional quality controls identify zero-value merchandise lines, missing customer identifiers, and other transaction classifications.

## Analytics Delivered

The dashboard provides:

- Gross sales, cancellations, and net merchandise transaction value
- Daily and monthly performance trends
- Product and country performance
- Customer purchasing behavior
- Data-quality indicators

Under the documented provisional rules, the full historical dataset produces **18,924,383.26 in net merchandise transaction value**, measured in the source data's monetary units.

## Engineering Practices

RevenueFlow demonstrates repeat-safe ingestion, source lineage, dimensional modeling, automated data-quality checks, financial reconciliation, regression testing, and continuous integration.

## Limitations and Future Development

RevenueFlow currently runs in a local environment and analyzes historical transactions. Its revenue rules are provisional rather than certified accounting treatments.

Future work includes a publicly accessible demonstration, cloud deployment, monitoring, and additional business analytics.