# RevenueFlow

**End-to-End Retail Analytics Engineering | Python · PostgreSQL · dbt · Streamlit**

RevenueFlow is an end-to-end retail analytics engineering project that transforms more than **1 million historical transaction records** into tested, analysis-ready datasets and an interactive business intelligence dashboard.

The project demonstrates how to design and build a reliable analytics system using Python, PostgreSQL, dbt, automated testing, data quality controls, and Streamlit.

Rather than simply visualizing a dataset, RevenueFlow focuses on **data reliability, financial metric consistency, reproducible transformations, and business-ready analytics**.

**Project status:** Working local implementation with validated historical financial calculations under documented provisional reporting rules. Public deployment is a planned enhancement.

\---

## 1\. Business Problem

Retail transaction datasets often contain complications that make financial reporting unreliable:

* Cancelled transactions and negative quantities
* Zero-price merchandise
* Missing customer identifiers
* Duplicate-looking records across overlapping source files
* Manual adjustments, fees, and postage
* Inconsistent reporting definitions

Simply calculating revenue by summing transaction values can produce misleading results.

**RevenueFlow addresses these challenges by building an auditable analytics pipeline with explicit financial classification rules, source-level lineage, automated tests, and reconciled reporting models.**

\---

## 2\. Technology Stack
**[Read the RevenueFlow Engineering Case Study](docs/case-study.md)**

|Component|Technology|
|-|-|
|Programming|Python|
|Data processing|pandas|
|Database|PostgreSQL 16|
|Data transformation|dbt, SQL|
|Dashboard|Streamlit|
|Testing|pytest, dbt tests|
|Infrastructure|Docker Compose|
|Version control|Git, GitHub|
|CI configuration|GitHub Actions|

\---

## 3\. Dataset

**Source:** [UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii)

**Attribution:** Daqing Chen, UCI Machine Learning Repository.

The dataset contains historical transactions from an online retail business.

|Dataset characteristic|Value|
|-|-|
|Original records|**1,067,371**|
|Reporting dates|**604**|
|First transaction date|December 1, 2009|
|Last transaction date|December 9, 2011|
|Source format|Excel|
|Source worksheets|2|

The final reporting month is incomplete and should not be compared directly with complete months.

Raw source data is not committed to the repository. RevenueFlow maintains source acquisition and checksum-verification functionality.

\---

## 4\. System Architecture

RevenueFlow follows a layered analytics architecture.

**Data flow:**

1. **Data acquisition:** Retrieve historical retail source data.
2. **Python ingestion:** Convert, validate, and load transaction records.
3. **PostgreSQL raw layer:** Preserve source records and lineage.
4. **dbt staging and intermediate layers:** Standardize data, classify transactions, and flag potential duplicate copies.
5. **dbt reporting marts:** Build reusable analytical tables for reporting.
6. **Streamlit dashboard:** Present interactive business metrics and visualizations.
7. **Automated testing:** Detect data quality problems and unexpected financial changes.

**Architecture flow:**

```text
UCI Online Retail II
        |
        v
Python Acquisition \& Validation
        |
        v
PostgreSQL Raw Data
        |
        v
dbt Staging Models
        |
        v
dbt Intermediate Models
(Transaction Classification \& Overlap Detection)
        |
        v
dbt Fact Tables \& Reporting Marts
        |
        v
Streamlit Analytics Dashboard
```

Source lineage is preserved using fields including `source\_sheet`, `source\_row\_number`, `batch\_id`, and `row\_hash`.

See [Architecture Documentation](docs/architecture.md) for implementation details.

\---

## 5\. Verified Historical Business Metrics

The following results were reconciled against the full historical dataset on **December 8, 2026**.

|Metric|Verified result|
|-|-:|
|Source transaction lines|1,067,371|
|Reporting days|604|
|Flagged potential cross-sheet duplicate copies|22,523|
|Gross merchandise sales|19,639,096.95|
|Signed merchandise cancellations|−714,713.69|
|**Net merchandise transaction value**|**18,924,383.26**|

Financial amounts are expressed in source monetary units.

### Financial reporting methodology

RevenueFlow distinguishes positive merchandise sales, cancellation lines, zero-value transactions, and non-merchandise adjustments.

Gross merchandise sales include qualifying positive-quantity merchandise transactions.

Signed merchandise cancellations include qualifying negative-quantity cancellation transactions.

Net merchandise transaction value is calculated as:

**Gross merchandise sales + Signed merchandise cancellations**

These figures represent **provisional merchandise-only reporting metrics**. They are not independently certified accounting revenue.

Complete financial definitions and assumptions are available in [Financial Metrics Documentation](docs/metrics.md).

\---

## 6\. Data Quality and Financial Reconciliation

### Cross-sheet overlap detection

The original dataset includes overlapping historical worksheets.

RevenueFlow preserves original source records and flags potential cross-sheet copies using source-record fingerprints and occurrence-aware matching.

**Verified findings:**

* 22,523 potential cross-sheet duplicate copies flagged
* All flagged copies fall between December 1 and December 9, 2010
* Excluded gross merchandise value: 408,522.49
* Excluded signed cancellations: −6,863.05
* **Potential net reporting impact: 401,659.44**

This is the calculated impact of RevenueFlow's documented exclusion policy, not independent proof that every flagged record represents a duplicated business event.

### Zero-value transaction handling

The historical audit also identified:

* 2,575 classified zero-value merchandise lines
* 3,420 source-level zero-value correction records
* 64 flagged cross-sheet copies among those corrections
* 3,356 remaining classified zero-value correction lines

These counts reconcile under the documented classification priority.

### Non-merchandise exclusions

RevenueFlow identified **1,301 non-duplicate cancellation-invoice lines** classified as non-merchandise.

Their combined signed transaction value is **−750,589.97**.

These entries include manual adjustments, fees, postage, and other non-merchandise records.

They are excluded from merchandise-only metrics under the provisional reporting rules. Their underlying accounting treatment has not been independently determined.

\---

## 7\. Interactive Analytics Dashboard



### Dashboard Preview

**Executive Overview**

![RevenueFlow Executive Overview](docs/Images/executive-overview.png)

**Revenue Analytics**

![RevenueFlow Revenue Analytics](docs/Images/revenue-analytics.png)

**Data Trust and Quality**

![RevenueFlow Data Quality](docs/Images/data-quality.png)

RevenueFlow includes a Streamlit dashboard for exploring historical retail performance.

Implemented analytical areas include:

* Gross sales, merchandise cancellations, and net merchandise value
* Daily and monthly financial trends
* Product-level performance
* Country-level revenue analysis
* Customer purchasing behavior
* Data quality and transaction classification summaries
* Interactive reporting-date filters

The dashboard uses transformed reporting data rather than independently redefining core financial metrics.

\---

## 8\. Testing and Data Reliability

RevenueFlow includes automated Python and dbt testing.

### Python tests

The Python test suite covers areas including:

* Data acquisition and conversion
* Ingestion behavior
* Repeat-safe pipeline processing
* Database integration
* Data profiling
* Quarantine handling
* Pipeline orchestration

### dbt tests

SQL-based tests cover:

* Raw-to-mart reconciliation
* Source-lineage loading behavior
* Cross-sheet overlap consistency
* Documented overlap-date boundaries
* Revenue reconciliation
* Historical headline metric baselines
* Staging data quality

The financial baseline test is designed to fail when documented historical totals unexpectedly change.

**Important limitation:** Automated reconciliation provides evidence of calculation consistency, but it does not independently establish the economic meaning of every transaction.

\---

## 9\. Run RevenueFlow Locally

The following instructions are for an **existing configured Windows development environment**.

### Start the dashboard

From the repository root:

```powershell
.\\.venv\\Scripts\\python.exe -m streamlit run dashboard/app.py
```

PostgreSQL must be running, the database configuration must be available locally, and the required reporting models must already exist.

### Run Python tests

```powershell
.\\.venv\\Scripts\\python.exe -m pytest tests -q
```

Database integration tests may require the separately configured test database.

### Run dbt tests

With the local PostgreSQL connection and required environment variables configured:

```powershell
.\\.venv-dbt\\Scripts\\dbt.exe test --project-dir .\\dbt --profiles-dir .\\dbt
```

A complete fresh-machine installation and reproducibility guide requires separate verification before public release.

**Security:** Real passwords, `.env` files, local database profiles, and raw customer transaction files must not be committed to GitHub.

\---

## 10\. Repository Structure

```text
revenueflow/
|
|-- src/revenueflow/        # Python pipeline
|-- dbt/                    # dbt models and tests
|-- dashboard/              # Streamlit dashboard
|-- tests/                  # Python tests
|-- sql/                    # SQL database definitions
|-- docs/                   # Technical documentation
|-- data/                   # Local data directory
|-- .github/workflows/      # CI workflows
|-- README.md
```

\---

## 11\. Key Engineering Skills Demonstrated

RevenueFlow demonstrates practical experience in:

* Python-based data engineering
* Relational database development
* Advanced SQL and data transformation
* Dimensional analytics modeling
* ETL/ELT pipeline development
* Financial metric definition and reconciliation
* Data validation and quality assurance
* Automated regression testing
* Interactive business intelligence
* Git-based software development
* Technical documentation

The project emphasizes **reliable data systems and defensible analytical results**, rather than dashboard design alone.

\---

## 12\. Future Enhancements

Planned areas for future development include:

* Publicly accessible demonstration environment
* Cloud deployment
* Automated deployment and monitoring
* Improved dashboard interface and navigation
* Expanded business analytics features
* Additional data quality monitoring
* Further validation of financial classification rules

These are future enhancements, not claims of currently deployed functionality.

\---

## 13\. Documentation

* [System Architecture](docs/architecture.md)
* [Financial Metrics and Definitions](docs/metrics.md)
* [Database Schema](docs/schema.md)
* [Engineering Milestones](docs/milestones.md)
* [Architecture Decision Records](docs/decisions/)

\---

**RevenueFlow — Building reliable analytics from raw retail transactions to decision-ready insights.**
