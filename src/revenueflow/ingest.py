
"""RevenueFlow: transactional ingestion for one business day."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import date
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq
import psycopg
from psycopg.types.json import Jsonb
from revenueflow.config import get_settings
from revenueflow.convert import SOURCE_COLUMNS


def file_checksum(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def text_value(value):
    if value is None or pd.isna(value):
        return None
    return str(value)


def _ingest_day_transactional(day: date) -> int:
    settings = get_settings()
    parquet_path = settings.landing_dir / "online_retail_ii.parquet"

    if not parquet_path.exists():
        raise FileNotFoundError(parquet_path)

    source_name = "online_retail_ii"
    checksum = file_checksum(parquet_path)

    with psycopg.connect(settings.database_url) as conn:
        with conn.cursor() as cur:

            # Prevent simultaneous loads of the same batch.
            cur.execute(
                "SELECT pg_advisory_xact_lock(hashtext(%s), hashtext(%s))",
                (source_name, f"{day}:{checksum}"),
            )

            # Has this exact source and date already succeeded?
            cur.execute(
                """
                SELECT batch_id
                FROM ops.ingestion_batches
                WHERE source_name = %s
                  AND partition_date = %s
                  AND file_sha256 = %s
                  AND status = 'succeeded'
                """,
                (source_name, day, checksum),
            )

            existing = cur.fetchone()
            if existing:
                print(f"Already loaded batch {existing[0]}. 0 new rows.")
                return 0

            cur.execute(
                """
                INSERT INTO ops.ingestion_batches
                    (source_name, partition_date, file_sha256, status)
                VALUES (%s, %s, %s, 'running')
                RETURNING batch_id
                """,
                (source_name, day, checksum),
            )
            batch_id = cur.fetchone()[0]

            count = 0
            rejected = []

            copy_sql = """
                COPY raw.online_retail_lines (
                    batch_id, source_sheet, source_row_number,
                    invoice, stock_code, description, quantity,
                    invoice_date, price, customer_id, country,
                    row_hash
                ) FROM STDIN
            """

            parquet = pq.ParquetFile(parquet_path)

            with cur.copy(copy_sql) as writer:
                for batch in parquet.iter_batches(batch_size=10000):
                    frame = batch.to_pandas()

                    dates = pd.to_datetime(
                        frame["InvoiceDate"],
                        format="mixed",
                        errors="raise",
                    ).dt.date

                    selected = frame.loc[dates.eq(day)]

                    for row in selected.to_dict("records"):

                        sheet = text_value(row["source_sheet"])
                        raw_number = row["source_row_number"]

                        try:
                            row_number = int(raw_number)
                        except (TypeError, ValueError, OverflowError):
                            row_number = None

                        if not sheet or row_number is None or row_number < 2:
                            payload = {
                                key: text_value(row.get(key))
                                for key in SOURCE_COLUMNS
                            }
                            payload["source_sheet"] = sheet
                            payload["source_row_number"] = text_value(raw_number)

                            rejected.append(
                                (
                                    batch_id,
                                    sheet,
                                    row_number,
                                    "invalid_source_lineage",
                                    Jsonb(payload),
                                )
                            )
                            continue

                        original = [
                            text_value(row[column])
                            for column in SOURCE_COLUMNS
                        ]

                        row_hash = hashlib.sha256(
                            json.dumps(
                                original,
                                ensure_ascii=False,
                                separators=(",", ":"),
                            ).encode("utf-8")
                        ).hexdigest()

                        writer.write_row(
                            (
                                batch_id,
                                sheet,
                                row_number,
                                *original,
                                row_hash,
                            )
                        )

                        count += 1


            # Save rejected records in the same transaction.
            if rejected:
                cur.executemany(
                    """
                    INSERT INTO ops.rejected_rows (
                        batch_id,
                        source_sheet,
                        source_row_number,
                        reason,
                        payload
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    rejected,
                )

            if count == 0 and not rejected:
                raise ValueError(f"No records found for {day}")

            cur.execute(
                """
                UPDATE ops.ingestion_batches
                SET status = 'succeeded',
                    row_count = %s,
                    rejected_count = %s,
                    finished_at = NOW()
                WHERE batch_id = %s
                """,
                (count, len(rejected), batch_id),
            )

    print(f"Successfully loaded {count} rows for {day}.")
    return count


def ingest_day(day: date) -> int:
    """Ingest a daily batch and record failed attempts."""
    try:
        return _ingest_day_transactional(day)

    except Exception as error:
        settings = get_settings()
        source = settings.landing_dir / "online_retail_ii.parquet"

        try:
            checksum = (
                file_checksum(source)
                if source.exists()
                else "source-unavailable"
            )

            with psycopg.connect(settings.database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO ops.ingestion_batches
                            (source_name, partition_date,
                             file_sha256, status,
                             error_message, finished_at)
                        VALUES (%s, %s, %s, 'failed', %s, NOW())
                        """,
                        (
                            "online_retail_ii",
                            day,
                            checksum,
                            type(error).__name__,
                        ),
                    )

        except Exception:
            import logging
            logging.getLogger(__name__).exception(
                "Unable to record failed ingestion"
            )

        raise

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--date",
        required=True,
        type=date.fromisoformat,
    )
    args = parser.parse_args()
    ingest_day(args.date)
