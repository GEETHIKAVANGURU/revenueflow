
"""RevenueFlow local pipeline orchestration and run logging."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import uuid
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parent


def get_database_url() -> str:
    """Read the local database connection without printing secrets."""
    env_file = ROOT / ".env"

    if env_file.exists():
        for line in env_file.read_text(
            encoding="utf-8-sig"
        ).splitlines():
            if line.lstrip().startswith("#"):
                continue

            key, separator, value = line.partition("=")

            if separator and key.strip() == "DATABASE_URL":
                return value.strip().strip('"').strip("'")

    return os.environ.get("DATABASE_URL", "")


def record_event(
    run_id: str,
    status: str,
    step: str,
    requested_date: str | None,
    duration_seconds: float,
    exit_code: int | None = None,
) -> None:
    """Append an execution event to a local JSONL audit log."""
    log_dir = ROOT / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    event = {
        "run_id": run_id,
        "timestamp_utc": datetime.now(
            timezone.utc
        ).isoformat(timespec="seconds"),
        "status": status,
        "step": step,
        "requested_date": requested_date,
        "duration_seconds": round(duration_seconds, 2),
        "exit_code": exit_code,
    }

    with (log_dir / "pipeline_runs.jsonl").open(
        "a", encoding="utf-8"
    ) as file:
        file.write(json.dumps(event) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run the RevenueFlow analytics pipeline"
    )

    parser.add_argument(
        "--date",
        type=date.fromisoformat,
        help="Optional transaction date (YYYY-MM-DD)",
    )

    args = parser.parse_args()

    run_id = uuid.uuid4().hex[:12]
    requested_date = (
        args.date.isoformat() if args.date else None
    )
    started = time.perf_counter()
    step = "preflight"

    record_event(
        run_id, "started", step, requested_date, 0
    )

    try:
        database_url = get_database_url()

        if not database_url:
            raise RuntimeError("DATABASE_URL is missing")

        connection = urlsplit(database_url)

        if connection.path != "/revenueflow":
            raise RuntimeError(
                "Runner must target the revenueflow database"
            )

        if not connection.password:
            raise RuntimeError("Database password is missing")

        dbt_exe = (
            ROOT / ".venv-dbt" / "Scripts" / "dbt.exe"
        )

        if not dbt_exe.exists():
            raise RuntimeError("dbt executable not found")

        env = os.environ.copy()
        env["DATABASE_URL"] = database_url
        env["REVENUEFLOW_DBT_PASSWORD"] = unquote(
            connection.password
        )

        if args.date is not None:
            step = "ingestion"
            print(
                f"Step 1: Ingesting {requested_date}",
                flush=True,
            )

            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "revenueflow.ingest",
                    "--date",
                    requested_date,
                ],
                cwd=ROOT,
                env=env,
                check=True,
            )
        else:
            print(
                "Step 1: No new ingestion requested.",
                flush=True,
            )

        step = "dbt_build"
        print(
            "Step 2: Building and testing dbt models...",
            flush=True,
        )

        subprocess.run(
            [
                str(dbt_exe),
                "build",
                "--project-dir",
                str(ROOT / "dbt"),
                "--profiles-dir",
                str(ROOT / "dbt"),
            ],
            cwd=ROOT,
            env=env,
            check=True,
        )

    except subprocess.CalledProcessError as error:
        exit_code = error.returncode or 1

        record_event(
            run_id,
            "failed",
            step,
            requested_date,
            time.perf_counter() - started,
            exit_code,
        )

        print(
            f"Pipeline FAILED at {step} "
            f"(exit code {exit_code})",
            file=sys.stderr,
        )
        return exit_code

    except (OSError, RuntimeError, ValueError) as error:
        record_event(
            run_id,
            "failed",
            step,
            requested_date,
            time.perf_counter() - started,
            1,
        )

        print(
            f"Pipeline FAILED at {step}: {error}",
            file=sys.stderr,
        )
        return 1

    record_event(
        run_id,
        "succeeded",
        "complete",
        requested_date,
        time.perf_counter() - started,
        0,
    )

    print(
        f"RevenueFlow pipeline completed successfully. "
        f"Run ID: {run_id}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
