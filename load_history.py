
"""Load every historical transaction date using RevenueFlow."""

import argparse

import pandas as pd
import pyarrow.parquet as pq
from psycopg.conninfo import conninfo_to_dict

from revenueflow.config import get_settings
from revenueflow.ingest import ingest_day


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()

    settings = get_settings()
    database = conninfo_to_dict(settings.database_url)

    if database.get("dbname") != "revenueflow":
        raise RuntimeError("STOP: Wrong target database")

    source = settings.landing_dir / "online_retail_ii.parquet"

    if not source.exists():
        raise FileNotFoundError(source)

    days = set()
    total = 0

    parquet = pq.ParquetFile(source)

    for batch in parquet.iter_batches(
        batch_size=25000,
        columns=["InvoiceDate"],
    ):
        dates = pd.to_datetime(
            batch.column(0).to_pandas(),
            format="mixed",
            errors="coerce",
        )

        if dates.isna().any():
            raise ValueError("Invalid transaction dates found")

        total += len(dates)
        days.update(dates.dt.date.tolist())

    days = sorted(days)

    print(f"Source rows: {total}")
    print(f"Transaction dates: {len(days)}")

    if total != 1067371 or len(days) != 604:
        raise RuntimeError("Source audit mismatch")

    selected_days = days[:args.limit]

    for number, day in enumerate(selected_days, start=1):
        print(f"\n[{number}/{len(selected_days)}] Loading {day}")
        ingest_day(day)

    print("\nHistorical ingestion run completed.")


if __name__ == "__main__":
    main()
