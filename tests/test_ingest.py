
"""Independent PostgreSQL ingestion integration test."""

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
def test_ingestion_and_replay(tmp_path, monkeypatch):
    settings = get_settings()

    # Explicitly target the separate test database.
    test_url = make_conninfo(
        settings.database_url,
        dbname="revenueflow_test",
    )

    assert conninfo_to_dict(test_url)["dbname"] == "revenueflow_test"

    day = date(2099, 1, 1)
    unique_id = uuid4().hex

    landing_dir = tmp_path / "landing"
    landing_dir.mkdir()

    parquet_path = landing_dir / "online_retail_ii.parquet"

    # Three synthetic rows; only two belong to the test date.
    first = {
        "Invoice": f"TEST-{unique_id}-1",
        "StockCode": "TEST001",
        "Description": "Synthetic product",
        "Quantity": "2",
        "InvoiceDate": "2099-01-01 10:00:00",
        "Price": "4.50",
        "Customer ID": "12345",
        "Country": "United Kingdom",
        "source_sheet": "Synthetic",
        "source_row_number": 2,
    }

    second = {
        **first,
        "Invoice": f"TEST-{unique_id}-2",
        "source_row_number": 3,
    }

    other_day = {
        **first,
        "Invoice": f"TEST-{unique_id}-3",
        "InvoiceDate": "2099-01-02 10:00:00",
        "source_row_number": 4,
    }

    pd.DataFrame(
        [first, second, other_day]
    ).to_parquet(parquet_path, index=False)

    checksum = ingestion.file_checksum(parquet_path)

    # Override settings only inside this test.
    monkeypatch.setattr(
        ingestion,
        "get_settings",
        lambda: replace(
            settings,
            data_dir=tmp_path,
            database_url=test_url,
        ),
    )

    params = ("online_retail_ii", day, checksum)

    def batch_state():
        with psycopg.connect(test_url) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT b.batch_id, b.row_count,
                           COUNT(r.batch_id)
                    FROM ops.ingestion_batches b
                    LEFT JOIN raw.online_retail_lines r
                      ON r.batch_id = b.batch_id
                    WHERE b.source_name = %s
                      AND b.partition_date = %s
                      AND b.file_sha256 = %s
                      AND b.status = 'succeeded'
                    GROUP BY b.batch_id, b.row_count
                    """,
                    params,
                )
                return cur.fetchall()

    try:
        # First load: exactly two matching transactions.
        assert ingestion.ingest_day(day) == 2

        first_state = batch_state()
        assert len(first_state) == 1
        assert first_state[0][1:] == (2, 2)

        # Second load: no additional transactions or batches.
        assert ingestion.ingest_day(day) == 0
        assert batch_state() == first_state

    finally:
        # Clean up only this test's uniquely identified batch.
        with psycopg.connect(test_url) as conn:
            with conn.cursor() as cur:
                batch_filter = """
                    SELECT batch_id
                    FROM ops.ingestion_batches
                    WHERE source_name = %s
                      AND partition_date = %s
                      AND file_sha256 = %s
                """

                for table in (
                    "ops.rejected_rows",
                    "raw.online_retail_lines",
                ):
                    cur.execute(
                        f"DELETE FROM {table} "
                        f"WHERE batch_id IN ({batch_filter})",
                        params,
                    )

                cur.execute(
                    """
                    DELETE FROM ops.ingestion_batches
                    WHERE source_name = %s
                      AND partition_date = %s
                      AND file_sha256 = %s
                    """,
                    params,
                )



@pytest.mark.integration
def test_failed_ingestion_is_logged_and_rolled_back(
    tmp_path, monkeypatch
):
    settings = get_settings()

    test_url = make_conninfo(
        settings.database_url,
        dbname="revenueflow_test",
    )
    assert conninfo_to_dict(test_url)["dbname"] == "revenueflow_test"

    day = date(2099, 2, 1)
    landing = tmp_path / "landing"
    landing.mkdir()
    path = landing / "online_retail_ii.parquet"

    invoice = f"FAIL-{uuid4().hex}"

    valid = {
        "Invoice": invoice,
        "StockCode": "TEST001",
        "Description": "Test product",
        "Quantity": "2",
        "InvoiceDate": "2099-02-01 10:00:00",
        "Price": "5.00",
        "Customer ID": "12345",
        "Country": "United Kingdom",
        "source_sheet": "Synthetic",
        "source_row_number": 2,
    }

    # Invalid Excel row number triggers a failure
    # after the first record has been processed.
    invalid = {
        **valid,
        "Invoice": invoice + "-BAD",
        "source_row_number": 2,
    }
    pd.DataFrame([valid, invalid]).to_parquet(path, index=False)

    checksum = ingestion.file_checksum(path)
    params = ("online_retail_ii", day, checksum)

    monkeypatch.setattr(
        ingestion,
        "get_settings",
        lambda: replace(
            settings,
            data_dir=tmp_path,
            database_url=test_url,
        ),
    )

    try:
        with pytest.raises(psycopg.errors.UniqueViolation):
            ingestion.ingest_day(day)

        with psycopg.connect(test_url) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT batch_id, status, error_message
                    FROM ops.ingestion_batches
                    WHERE source_name = %s
                      AND partition_date = %s
                      AND file_sha256 = %s
                    """,
                    params,
                )
                batches = cur.fetchall()

                assert len(batches) == 1
                assert batches[0][1] == "failed"
                assert batches[0][2] == "UniqueViolation"

                cur.execute(
                    """
                    SELECT COUNT(*)
                    FROM raw.online_retail_lines
                    WHERE batch_id = %s
                    """,
                    (batches[0][0],),
                )
                assert cur.fetchone()[0] == 0

    finally:
        # Remove only this test's records.
        with psycopg.connect(test_url) as conn:
            with conn.cursor() as cur:
                for table in (
                    "ops.rejected_rows",
                    "raw.online_retail_lines",
                ):
                    cur.execute(
                        f"DELETE FROM {table} WHERE batch_id IN ("
                        "SELECT batch_id FROM ops.ingestion_batches "
                        "WHERE source_name = %s "
                        "AND partition_date = %s "
                        "AND file_sha256 = %s)",
                        params,
                    )

                cur.execute(
                    """
                    DELETE FROM ops.ingestion_batches
                    WHERE source_name = %s
                      AND partition_date = %s
                      AND file_sha256 = %s
                    """,
                    params,
                )
