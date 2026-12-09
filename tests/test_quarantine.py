
"""Verify rejected-record quarantine in the test database."""

from dataclasses import replace
from datetime import date
from uuid import uuid4

import pandas as pd
import psycopg
import pytest
from psycopg.conninfo import conninfo_to_dict, make_conninfo

import revenueflow.ingest as ingestion
from revenueflow.config import get_settings


@pytest.mark.integration
def test_invalid_row_is_quarantined(tmp_path, monkeypatch):
    settings = get_settings()
    test_url = make_conninfo(
        settings.database_url,
        dbname="revenueflow_test",
    )

    assert conninfo_to_dict(test_url)["dbname"] == "revenueflow_test"

    day = date(2099, 3, 1)
    landing = tmp_path / "landing"
    landing.mkdir()
    path = landing / "online_retail_ii.parquet"

    unique = uuid4().hex

    base = {
        "Invoice": f"Q-{unique}",
        "StockCode": "TEST001",
        "Description": "Test product",
        "Quantity": "2",
        "InvoiceDate": "2099-03-01 10:00:00",
        "Price": "5.00",
        "Customer ID": "12345",
        "Country": "United Kingdom",
        "source_sheet": "Synthetic",
        "source_row_number": 2,
    }

    rows = [
        base,
        {**base, "Invoice": f"Q-{unique}-2",
         "source_row_number": 3},
        {**base, "Invoice": f"Q-{unique}-BAD",
         "source_row_number": 1},
    ]

    pd.DataFrame(rows).to_parquet(path, index=False)
    checksum = ingestion.file_checksum(path)

    monkeypatch.setattr(
        ingestion,
        "get_settings",
        lambda: replace(
            settings,
            data_dir=tmp_path,
            database_url=test_url,
        ),
    )

    params = (day, checksum)

    try:
        assert ingestion.ingest_day(day) == 2

        with psycopg.connect(test_url) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT batch_id, status,
                           row_count, rejected_count
                    FROM ops.ingestion_batches
                    WHERE partition_date = %s
                      AND file_sha256 = %s
                    """,
                    params,
                )

                batches = cur.fetchall()
                assert len(batches) == 1

                batch_id, status, loaded, rejected = batches[0]
                assert (status, loaded, rejected) == (
                    "succeeded", 2, 1
                )

                cur.execute(
                    """
                    SELECT COUNT(*)
                    FROM raw.online_retail_lines
                    WHERE batch_id = %s
                    """,
                    (batch_id,),
                )
                assert cur.fetchone()[0] == 2

                cur.execute(
                    """
                    SELECT reason, source_row_number
                    FROM ops.rejected_rows
                    WHERE batch_id = %s
                    """,
                    (batch_id,),
                )
                assert cur.fetchall() == [
                    ("invalid_source_lineage", 1)
                ]

        # Replaying must not add more rows.
        assert ingestion.ingest_day(day) == 0

    finally:
        # Remove only this synthetic test batch.
        with psycopg.connect(test_url) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT batch_id
                    FROM ops.ingestion_batches
                    WHERE partition_date = %s
                      AND file_sha256 = %s
                    """,
                    params,
                )
                ids = [row[0] for row in cur.fetchall()]

                for batch_id in ids:
                    cur.execute(
                        "DELETE FROM ops.rejected_rows "
                        "WHERE batch_id = %s",
                        (batch_id,),
                    )
                    cur.execute(
                        "DELETE FROM raw.online_retail_lines "
                        "WHERE batch_id = %s",
                        (batch_id,),
                    )
                    cur.execute(
                        "DELETE FROM ops.ingestion_batches "
                        "WHERE batch_id = %s",
                        (batch_id,),
                    )
