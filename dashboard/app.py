
"""RevenueFlow — Retail Intelligence Dashboard."""

import os
from pathlib import Path

import altair as alt
import pandas as pd
import psycopg
import streamlit as st


ROOT = Path(__file__).resolve().parents[1]

st.set_page_config(
    page_title="RevenueFlow | Retail Intelligence",
    page_icon="📊",
    layout="wide",
)

# Dashboard navigation and reporting context

with st.sidebar:
    st.title("RevenueFlow")
    st.caption("Retail Intelligence Platform")

    st.divider()
    st.subheader("Navigation")

    st.markdown(
        """
        - [Executive Overview](#executive-overview)
        - [Revenue Performance](#revenue-performance)
        - [Monthly Revenue](#monthly-net-merchandise-revenue)
        - [Product Analytics](#top-10-products)
        - [Country Analytics](#revenue-by-country)
        - [Data Trust & Quality](#data-trust-quality)
        - [Customer Intelligence](#customer-intelligence)
        """
    )

    st.divider()
    st.subheader("Dataset Information")

    st.caption("Source: UCI Online Retail II")
    st.caption("Period: Dec 2009 – Dec 2011")
    st.caption("Historical records, not live transactions")

    st.info(
        "Revenue figures use provisional merchandise "
        "classification and duplicate-exclusion rules."
    )


def get_database_url():
    env_path = ROOT / ".env"

    if env_path.exists():
        for line in env_path.read_text(
            encoding="utf-8-sig"
        ).splitlines():
            key, separator, value = line.partition("=")

            if separator and key.strip() == "DATABASE_URL":
                return value.strip().strip('"').strip("'")

    return os.environ.get("DATABASE_URL")


@st.cache_data(ttl=300, show_spinner=False)
def query_database(sql, params=()):
    database_url = get_database_url()

    if not database_url:
        raise RuntimeError("DATABASE_URL is missing")

    with psycopg.connect(
        database_url,
        connect_timeout=10,
    ) as connection:
        with connection.cursor() as cursor:
            cursor.execute(sql, params)

            columns = [
                column.name
                for column in cursor.description
            ]

            return pd.DataFrame(
                cursor.fetchall(),
                columns=columns,
            )


st.title("RevenueFlow")
st.caption(
    "Retail Intelligence | Data Engineering & Analytics"
)

st.markdown(
    "Explore historical retail performance using "
    "validated PostgreSQL and dbt models."
)

if st.button("Refresh data"):
    st.cache_data.clear()
    st.rerun()

try:
    bounds = query_database("""
        SELECT
            MIN(invoice_date) AS first_date,
            MAX(invoice_date) AS last_date
        FROM staging_marts.mart_daily_revenue
    """)

    first_date = bounds.iloc[0]["first_date"]
    last_date = bounds.iloc[0]["last_date"]

    if first_date is None or last_date is None:
        st.warning("No reporting data is available.")
        st.stop()

    selected_dates = st.date_input(
        "Select reporting period",
        value=(first_date, last_date),
        min_value=first_date,
        max_value=last_date,
    )

    if len(selected_dates) != 2:
        st.info("Select both start and end dates.")
        st.stop()

    start_date, end_date = selected_dates

    daily = query_database(
        """
        SELECT
            invoice_date,
            gross_sales::double precision AS gross_sales,
            cancellations::double precision AS cancellations,
            net_revenue::double precision AS net_revenue
        FROM staging_marts.mart_daily_revenue
        WHERE invoice_date BETWEEN %s AND %s
        ORDER BY invoice_date
        """,
        (start_date, end_date),
    )

    if daily.empty:
        st.warning("No transactions in this date range.")
        st.stop()

    daily["invoice_date"] = pd.to_datetime(
        daily["invoice_date"]
    )

    gross = daily["gross_sales"].sum()
    cancellations = daily["cancellations"].sum()
    net = daily["net_revenue"].sum()

    st.divider()
    st.subheader("Executive Overview")


    col1, col2, col3, col4 = st.columns(4)

    with col1:
        with st.container(border=True):
            st.metric(
                "Net Merchandise Revenue",
                f"{net:,.2f}",
            )

    with col2:
        with st.container(border=True):
            st.metric(
                "Gross Merchandise Sales",
                f"{gross:,.2f}",
            )

    with col3:
        with st.container(border=True):
            st.metric(
                "Cancellations",
                f"{cancellations:,.2f}",
            )

    with col4:
        with st.container(border=True):
            st.metric(
                "Reporting Days",
                f"{len(daily):,}",
            )

    st.caption(
        "Financial amounts are in source monetary units. "
        "Revenue recognition rules are provisional."
    )

    st.divider()
    st.subheader("Revenue Performance")

    st.line_chart(
        daily.set_index("invoice_date")[
            ["gross_sales", "net_revenue"]
        ],
        x_label="Transaction date",
        y_label="Revenue",
    )

    monthly = (
        daily.assign(
            month=daily["invoice_date"].dt.to_period("M")
        )
        .groupby("month", as_index=False)[
            ["gross_sales", "net_revenue"]
        ]
        .sum()
    )

    monthly["month"] = monthly["month"].astype(str)

    st.subheader("Monthly Net Merchandise Revenue")

    st.bar_chart(
        monthly.set_index("month")["net_revenue"],
        x_label="Month",
        y_label="Net merchandise revenue",
    )

    if "2011-12" in monthly["month"].values:
        st.info(
            "Reporting note: December 2011 is a partial month "
            "(December 1–9 only). Its revenue should not be "
            "compared directly with complete months."
        )

    st.divider()

    left, right = st.columns(2)

    with left:
        st.subheader("Top 10 Products")

        products = query_database(
            """
            SELECT
                f.stock_code,
                COALESCE(
                    NULLIF(TRIM(p.product_description), ''),
                    'Unknown Product'
                ) AS product_description,
                SUM(
                    f.net_merchandise_amount
                )::double precision AS net_revenue
            FROM staging_marts.fct_retail_lines f
            LEFT JOIN staging_marts.dim_products p
                ON f.stock_code = p.stock_code
            WHERE f.invoice_date BETWEEN %s AND %s
              AND NOT f.is_cross_sheet_duplicate
              AND f.line_type = 'merchandise'
            GROUP BY
                f.stock_code,
                p.product_description
            ORDER BY net_revenue DESC
            LIMIT 10
            """,
            (start_date, end_date),
        )


        if not products.empty:
            products["product_label"] = (
                products["stock_code"].astype(str)
                + " | "
                + products["product_description"].str.slice(0, 32)
            )

            product_chart = (
                alt.Chart(products)
                .mark_bar(cornerRadiusEnd=4)
                .encode(
                    x=alt.X(
                        "net_revenue:Q",
                        title="Net merchandise revenue",
                    ),
                    y=alt.Y(
                        "product_label:N",
                        sort="-x",
                        title="Product",
                    ),
                    tooltip=[
                        alt.Tooltip(
                            "stock_code:N",
                            title="Stock Code",
                        ),
                        alt.Tooltip(
                            "product_description:N",
                            title="Full Product Description",
                        ),
                        alt.Tooltip(
                            "net_revenue:Q",
                            title="Net Revenue",
                            format=",.2f",
                        ),
                    ],
                )
                .properties(height=380)
            )

            st.altair_chart(
                product_chart,
                width="stretch",
            )
        else:
            st.info("No product revenue for this period.")

    with right:

        st.subheader("Revenue by Country")
        exclude_uk = st.checkbox(
            "Exclude UK to compare other countries",
            value=False,
        )
        countries = query_database(
            """
            SELECT
                COALESCE(country, 'Unknown') AS country,
                SUM(
                    net_merchandise_amount
                )::double precision AS net_revenue
            FROM staging_marts.fct_retail_lines
            WHERE invoice_date BETWEEN %s AND %s
              AND NOT is_cross_sheet_duplicate
            GROUP BY country
            ORDER BY net_revenue DESC
            LIMIT 11
            """,
            (start_date, end_date),
        )
        if exclude_uk:
            countries = countries[
                countries["country"] != "United Kingdom"
            ]

        countries = countries.head(10)
        if not countries.empty:
            st.bar_chart(
                countries.set_index("country")[
                    "net_revenue"
                ],
                horizontal=True,
            )

    st.divider()
    st.subheader("Data Trust & Quality")

    quality = query_database(
        """
        SELECT
            COUNT(*) AS total_source_lines,

            COUNT(*) FILTER (
                WHERE is_cross_sheet_duplicate
            ) AS flagged_overlap_lines,

            COUNT(*) FILTER (
                WHERE NOT is_cross_sheet_duplicate
                  AND revenue_category = 'zero_value_merchandise'
            ) AS zero_value_merchandise_lines,

            COUNT(*) FILTER (
                WHERE NOT is_cross_sheet_duplicate
                  AND customer_id IS NULL
            ) AS missing_customer_id_lines

        FROM staging_marts.fct_retail_lines
        WHERE invoice_date BETWEEN %s AND %s
        """,
        (start_date, end_date),
    )

    q = quality.iloc[0]

    dq1, dq2, dq3 = st.columns(3)

    dq1.metric(
        "Flagged Cross-Sheet Copies",
        f"{int(q['flagged_overlap_lines']):,}",
    )

    dq2.metric(
        "Zero-Value Merchandise Lines",
        f"{int(q['zero_value_merchandise_lines']):,}",
    )

    dq3.metric(
        "Missing Customer ID Lines",
        f"{int(q['missing_customer_id_lines']):,}",
    )

    st.caption(
        "Data-quality metrics follow the selected reporting period. "
        "Flagged cross-sheet copies are preserved in source records "
        "but excluded from revenue calculations. "
        "Overlap classification is provisional."
    )

    st.divider()
    st.subheader("Customer Intelligence")

    st.caption(
        "Analysis covers identified customers only. "
        "Purchase frequency counts distinct invoices containing "
        "positive-value merchandise sales."
    )

    customers = query_database(
        """
        SELECT
            customer_id,

            COUNT(DISTINCT invoice) FILTER (
                WHERE revenue_category = 'gross_sale'
            ) AS purchase_invoices,

            COALESCE(
                SUM(net_merchandise_amount),
                0
            )::double precision AS net_revenue

        FROM staging_marts.fct_retail_lines

        WHERE invoice_date BETWEEN %s AND %s
          AND NOT is_cross_sheet_duplicate
          AND customer_id IS NOT NULL

        GROUP BY customer_id
        """,
        (start_date, end_date),
    )

    if not customers.empty:

        purchasing_customers = customers[
            customers["purchase_invoices"] > 0
        ]

        customer_count = len(purchasing_customers)

        repeat_customers = (
            purchasing_customers["purchase_invoices"] >= 2
        ).sum()

        repeat_rate = (
            repeat_customers / customer_count * 100
            if customer_count > 0
            else 0
        )

        known_customer_revenue = (
            customers["net_revenue"].sum()
        )

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Known Purchasing Customers",
            f"{customer_count:,}",
        )

        c2.metric(
            "Repeat Purchasing Customers",
            f"{repeat_customers:,}",
        )

        c3.metric(
            "Repeat Purchase Rate",
            f"{repeat_rate:.1f}%",
        )

        st.metric(
            "Net Revenue Attributed to Known Customers",
            f"{known_customer_revenue:,.2f}",
        )

        st.subheader("Top 10 Customers by Net Revenue")

        top_customers = (
            customers.nlargest(10, "net_revenue")
            .copy()
        )

        top_customers["customer_id"] = (
            top_customers["customer_id"].astype(str)
        )


        customer_chart = (
            alt.Chart(top_customers)
            .mark_bar(cornerRadiusEnd=4)
            .encode(
                x=alt.X(
                    "net_revenue:Q",
                    title="Net merchandise revenue",
                ),
                y=alt.Y(
                    "customer_id:N",
                    sort="-x",
                    title="Customer ID",
                ),
                tooltip=[
                    alt.Tooltip(
                        "customer_id:N",
                        title="Customer ID",
                    ),
                    alt.Tooltip(
                        "net_revenue:Q",
                        title="Net revenue",
                        format=",.2f",
                    ),
                ],
            )
            .properties(height=360)
        )

        st.altair_chart(
            customer_chart,
            width="stretch",
        )


    else:
        st.info(
            "No identifiable customers in this period."
        )

    st.divider()
    st.caption(
        "Source: UCI Online Retail II (2009–2011). "
        "Historical analysis; not live retail transactions. "
        "RevenueFlow | PostgreSQL + Python + dbt + Streamlit"
    )

except Exception as error:
    st.error(
        "Dashboard could not load its data. "
        "Check PostgreSQL, your .env configuration, "
        "and the dbt models."
    )
    st.caption(
        f"Error type: {type(error).__name__}. "
        "Database credentials are not displayed."
    )
    st.stop()
