from pathlib import Path

import pandas as pd
import pytest

from revenueflow.convert import (
    LINEAGE_COLUMNS,
    SOURCE_COLUMNS,
    SchemaDriftError,
    read_workbook,
    write_landing,
)
from tests.conftest import HEADER, SHEET_A, SHEET_B, build_workbook


def test_reads_all_sheets_with_lineage(workbook: Path):
    df = read_workbook(workbook)
    assert list(df.columns) == [*SOURCE_COLUMNS, *LINEAGE_COLUMNS]
    assert len(df) == len(SHEET_A) + len(SHEET_B)
    assert df["source_sheet"].value_counts().to_dict() == {"Sheet A": 4, "Sheet B": 3}
    # Excel row 2 is the first data row of each sheet.
    first_b = df[df["source_sheet"] == "Sheet B"].iloc[0]
    assert first_b["source_row_number"] == 2


def test_mixed_type_invoices_survive_as_text(workbook: Path):
    df = read_workbook(workbook)
    invoices = set(df["Invoice"])
    assert {"100001", "C100002", "A100005"} <= invoices
    assert not any(v.endswith(".0") for v in invoices)


def test_integer_customer_ids_are_not_float_formatted(workbook: Path):
    df = read_workbook(workbook)
    assert "50001" in set(df["Customer ID"].dropna())


def test_missing_values_stay_missing(workbook: Path):
    df = read_workbook(workbook)
    assert df["Customer ID"].isna().sum() == 3


def test_header_drift_is_rejected(tmp_path: Path):
    bad_header = [*HEADER[:-1], "Region"]
    path = build_workbook(tmp_path / "bad.xlsx", {"S": SHEET_A}, header=bad_header)
    with pytest.raises(SchemaDriftError, match="Region"):
        read_workbook(path)


def test_column_order_drift_is_rejected(tmp_path: Path):
    swapped = [HEADER[1], HEADER[0], *HEADER[2:]]
    path = build_workbook(tmp_path / "swapped.xlsx", {"S": SHEET_A}, header=swapped)
    with pytest.raises(SchemaDriftError):
        read_workbook(path)


def test_parquet_round_trip_preserves_nulls(workbook: Path, tmp_path: Path):
    pytest.importorskip("pyarrow")
    df = read_workbook(workbook)
    out = write_landing(df, tmp_path / "landing" / "x.parquet")
    back = pd.read_parquet(out)
    assert len(back) == len(df)
    assert back["Customer ID"].isna().sum() == df["Customer ID"].isna().sum()
    assert not (tmp_path / "landing" / "x.parquet.part").exists()
