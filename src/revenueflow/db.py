"""Database bootstrap: apply idempotent DDL files in order, then verify.

Why not docker-entrypoint-initdb.d? Those scripts run only when the data volume is first
created, so a change to them is silently ignored on an existing volume. Applying DDL from
Python on every `db-init` behaves the same on a fresh CI container and on a laptop volume.
"""

from __future__ import annotations

import logging
from pathlib import Path

import psycopg

from revenueflow.config import PROJECT_ROOT

log = logging.getLogger(__name__)

DDL_DIR = PROJECT_ROOT / "sql" / "ddl"
PYTHON_OWNED_SCHEMAS = ("raw", "ops")


def ddl_files(ddl_dir: Path = DDL_DIR) -> list[Path]:
    return sorted(ddl_dir.glob("*.sql"))


def apply_ddl(database_url: str, ddl_dir: Path = DDL_DIR) -> list[str]:
    applied = []
    # One transaction: either every file applies or none do.
    with psycopg.connect(database_url) as conn, conn.cursor() as cur:
        for path in ddl_files(ddl_dir):
            log.info("Applying %s", path.name)
            cur.execute(path.read_text())
            applied.append(path.name)
    return applied


def missing_schemas(database_url: str) -> list[str]:
    with psycopg.connect(database_url) as conn, conn.cursor() as cur:
        cur.execute(
            "select schema_name from information_schema.schemata where schema_name = any(%s)",
            (list(PYTHON_OWNED_SCHEMAS),),
        )
        present = {row[0] for row in cur.fetchall()}
    return [s for s in PYTHON_OWNED_SCHEMAS if s not in present]
