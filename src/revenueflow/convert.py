"""Convert the source workbook into a single landing file.

Design choice: every source column is read as TEXT. The landing zone is a faithful copy of
what the source said, not what we wish it said. Typing ("is this a number? a date?") happens
later in dbt staging, where a bad value becomes a visible, testable problem instead of a
crash or a silent coercion during load.
"""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

log = logging.getLogger(__name__)

SOURCE_COLUMNS: tuple[str, ...] = (
    "Invoice",
    "StockCode",
    "Description",
    "Quantity",
    "InvoiceDate",
    "Price",
    "Customer ID",
    "Country",
)
LINEAGE_COLUMNS: tuple[str, ...] = ("source_sheet", "source_row_number")


class SchemaDriftError(ValueError):
    """A sheet's header does not match the expected source contract."""


def validate_header(sheet_name: str, columns: list[str]) -> None:
    actual = [str(c).strip() for c in columns]
    if actual != list(SOURCE_COLUMNS):
        missing = sorted(set(SOURCE_COLUMNS) - set(actual))
        unexpected = sorted(set(actual) - set(SOURCE_COLUMNS))
        raise SchemaDriftError(
            f"Sheet {sheet_name!r}: header mismatch. missing={missing} "
            f"unexpected={unexpected} order={actual}"
        )


def read_workbook(path: Path) -> pd.DataFrame:
    """Read every sheet as text, enforce the header contract, and attach lineage so any
    landing row can be traced back to its exact sheet and Excel row."""
    sheets: dict[str, pd.DataFrame] = pd.read_excel(
        path, sheet_name=None, dtype=str, engine="openpyxl"
    )
    if not sheets:
        raise SchemaDriftError(f"{path.name} contains no sheets")

    frames = []
    for sheet_name, df in sheets.items():
        validate_header(sheet_name, list(df.columns))
        df = df.copy()
        df.columns = list(SOURCE_COLUMNS)
        df["source_sheet"] = sheet_name
        # Excel row numbers are 1-based and row 1 is the header.
        df["source_row_number"] = range(2, len(df) + 2)
        log.info("Read sheet %r: %d rows", sheet_name, len(df))
        frames.append(df)

    combined = pd.concat(frames, ignore_index=True)
    text_cols = list(SOURCE_COLUMNS) + ["source_sheet"]
    combined[text_cols] = combined[text_cols].astype("string")
    combined["source_row_number"] = combined["source_row_number"].astype("int64")
    return combined


def write_landing(df: pd.DataFrame, out_path: Path) -> Path:
    """Write Parquet atomically. Parquet (unlike CSV) keeps the difference between a missing
    value and an empty string, which matters for columns like Customer ID."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_suffix(out_path.suffix + ".part")
    df.to_parquet(tmp, index=False, engine="pyarrow")
    tmp.replace(out_path)
    log.info("Wrote %d rows to %s", len(df), out_path)
    return out_path


def convert(workbook: Path, landing_dir: Path) -> Path:
    df = read_workbook(workbook)
    return write_landing(df, landing_dir / "online_retail_ii.parquet")
