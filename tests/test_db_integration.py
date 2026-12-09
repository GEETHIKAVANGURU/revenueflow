
"""PostgreSQL integration tests using an isolated test database."""

import os

import pytest

pytestmark = pytest.mark.integration

psycopg = pytest.importorskip("psycopg")

from psycopg.conninfo import conninfo_to_dict, make_conninfo


@pytest.fixture
def database_url() -> str:
    from revenueflow.config import get_settings

    # Read from the same configuration as the pipeline.
    url = get_settings().database_url

    # Never use the main database for integration tests.
    test_url = make_conninfo(
        url,
        dbname="revenueflow_test",
    )

    assert (
        conninfo_to_dict(test_url)["dbname"]
        == "revenueflow_test"
    )

    return test_url


def test_db_init_is_idempotent(database_url: str):
    from revenueflow.db import apply_ddl, missing_schemas

    first = apply_ddl(database_url)
    second = apply_ddl(database_url)

    assert first == second
    assert missing_schemas(database_url) == []


def existing_dbt_schemas(database_url: str) -> set[str]:
    with psycopg.connect(database_url) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT schema_name
                FROM information_schema.schemata
                WHERE schema_name IN (
                    'staging',
                    'intermediate',
                    'marts'
                )
                """
            )

            return {row[0] for row in cur.fetchall()}


def test_python_does_not_create_dbt_owned_schemas(
    database_url: str,
):
    from revenueflow.db import apply_ddl

    before = existing_dbt_schemas(database_url)

    apply_ddl(database_url)

    after = existing_dbt_schemas(database_url)

    # Python DDL must not introduce dbt-owned schemas.
    assert after == before
