
"""Central configuration for RevenueFlow."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_SOURCE_URL = (
    "https://archive.ics.uci.edu/static/public/502/"
    "online+retail+ii.zip"
)


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    manifest_path: Path
    database_url: str
    source_url: str

    @property
    def download_dir(self) -> Path:
        return self.data_dir / "download"

    @property
    def landing_dir(self) -> Path:
        return self.data_dir / "landing"


def get_database_url() -> str:
    """Load credentials from the environment or local .env file."""

    # Explicit environment variables take priority.
    environment_url = os.getenv("DATABASE_URL")

    if environment_url:
        return environment_url

    # Local development: read the project's .env file.
    env_path = PROJECT_ROOT / ".env"

    if env_path.is_file():
        for line in env_path.read_text(
            encoding="utf-8-sig"
        ).splitlines():
            key, separator, value = line.partition("=")

            if separator and key.strip() == "DATABASE_URL":
                database_url = value.strip().strip('"').strip("'")

                if database_url:
                    return database_url

    raise RuntimeError(
        "DATABASE_URL is not configured. "
        "Set the environment variable or add it to .env."
    )


def get_settings() -> Settings:
    return Settings(
        data_dir=Path(
            os.getenv(
                "REVENUEFLOW_DATA_DIR",
                PROJECT_ROOT / "data",
            )
        ),
        manifest_path=Path(
            os.getenv(
                "REVENUEFLOW_MANIFEST",
                PROJECT_ROOT / "data_manifest.json",
            )
        ),
        database_url=get_database_url(),
        source_url=os.getenv(
            "REVENUEFLOW_SOURCE_URL",
            DEFAULT_SOURCE_URL,
        ),
    )
