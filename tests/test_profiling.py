from pathlib import Path

from revenueflow.convert import read_workbook
from revenueflow.profiling import build_profile, render_markdown


def profile_of(workbook: Path) -> dict:
    return build_profile(read_workbook(workbook))


def test_invoice_prefixes(workbook: Path):
    assert profile_of(workbook)["invoice_prefixes"] == {"": 5, "C": 1, "A": 1}


def test_quantity_and_price_signs(workbook: Path):
    p = profile_of(workbook)
    assert p["quantity"] == {"unparseable": 0, "negative": 1, "zero": 0, "positive": 6}
    assert p["price"]["zero"] == 1
    assert p["price"]["negative"] == 1


def test_customer_ids(workbook: Path):
    c = profile_of(workbook)["customer_id"]
    assert c == {"missing_rows": 3, "distinct_customers": 2, "float_formatted": 0}


def test_nonstandard_stock_codes(workbook: Path):
    s = profile_of(workbook)["stock_codes"]
    assert s["nonstandard_rows"] == 3
    assert s["top_nonstandard"] == {"POST": 2, "B": 1}


def test_product_renamed_over_time(workbook: Path):
    # 10002 appears as both "TEST PLATE" and "TEST DINNER PLATE".
    assert profile_of(workbook)["codes_with_multiple_descriptions"] == 1


def test_duplicates_across_sheets(workbook: Path):
    d = profile_of(workbook)["duplicates"]
    assert d == {"rows_in_duplicate_groups": 2, "extra_copies": 1, "groups_spanning_sheets": 1}


def test_date_range(workbook: Path):
    d = profile_of(workbook)["invoice_date"]
    assert d["unparseable"] == 0
    assert d["min"].startswith("2020-01-02")
    assert d["max"].startswith("2020-02-02")


def test_report_renders_every_section(workbook: Path):
    md = render_markdown(profile_of(workbook), "fixture.parquet")
    for heading in [
        "Null counts",
        "Invoice number prefixes",
        "Exact duplicates",
        "Findings and modeling decisions",
    ]:
        assert heading in md
