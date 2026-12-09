"""Shared fixtures.

The workbook below is a tiny HAND-WRITTEN fixture that imitates the *shape* of the source
(two sheets, mixed-type invoice numbers, blanks). It is not real data and says nothing about
the real dataset's statistics. Its only job is to exercise edge cases deterministically.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest
from openpyxl import Workbook

HEADER = [
    "Invoice",
    "StockCode",
    "Description",
    "Quantity",
    "InvoiceDate",
    "Price",
    "Customer ID",
    "Country",
]

SHEET_A = [
    [100001, "10001A", "TEST MUG", 6, datetime(2020, 1, 2, 9, 30), 2.5, 50001, "Testland"],
    [100001, "10002", "TEST PLATE", 12, datetime(2020, 1, 2, 9, 30), 1.25, 50001, "Testland"],
    ["C100002", "10001A", "TEST MUG", -2, datetime(2020, 1, 3, 10, 0), 2.5, 50001, "Testland"],
    [100003, "POST", "POSTAGE", 1, datetime(2020, 1, 4, 11, 0), 15, None, "Otherland"],
]
SHEET_B = [
    [100003, "POST", "POSTAGE", 1, datetime(2020, 1, 4, 11, 0), 15, None, "Otherland"],
    [100004, "10002", "TEST DINNER PLATE", 3, datetime(2020, 2, 1, 8, 0), 0, 50002, "Testland"],
    ["A100005", "B", "Adjust bad debt", 1, datetime(2020, 2, 2, 8, 0), -5.5, None, "Testland"],
]


def build_workbook(path: Path, sheets: dict[str, list[list]], header=HEADER) -> Path:
    wb = Workbook()
    wb.remove(wb.active)
    for name, rows in sheets.items():
        ws = wb.create_sheet(name)
        ws.append(header)
        for row in rows:
            ws.append(row)
    wb.save(path)
    return path


@pytest.fixture
def workbook(tmp_path: Path) -> Path:
    return build_workbook(tmp_path / "fixture.xlsx", {"Sheet A": SHEET_A, "Sheet B": SHEET_B})
