"""Command-line entry point: `revenueflow <command>`.

Every command exits non-zero on failure, so Make, Docker, and GitHub Actions all stop
at the first broken step instead of carrying bad state forward.
"""

from __future__ import annotations

import argparse
import logging
import sys

from revenueflow.config import get_settings

log = logging.getLogger("revenueflow")


def cmd_acquire(_: argparse.Namespace) -> int:
    from revenueflow.acquire import acquire

    s = get_settings()
    workbook = acquire(s.source_url, s.download_dir, s.manifest_path)
    log.info("Workbook ready at %s", workbook)
    return 0


def cmd_convert(_: argparse.Namespace) -> int:
    from revenueflow.convert import convert

    s = get_settings()
    workbooks = sorted(s.download_dir.glob("*.xlsx"))
    if len(workbooks) != 1:
        log.error(
            "Expected one .xlsx in %s, found %d. Run `acquire` first.",
            s.download_dir,
            len(workbooks),
        )
        return 1
    convert(workbooks[0], s.landing_dir)
    return 0


def cmd_profile(args: argparse.Namespace) -> int:
    import pandas as pd

    from revenueflow.profiling import build_profile, render_markdown

    s = get_settings()
    landing = s.landing_dir / "online_retail_ii.parquet"
    if not landing.exists():
        log.error("%s not found. Run `convert` first.", landing)
        return 1
    df = pd.read_parquet(landing)
    report = render_markdown(build_profile(df), landing.name)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(report)
    log.info("Profiling report written to %s", args.output)
    return 0


def cmd_db_init(_: argparse.Namespace) -> int:
    from revenueflow.db import apply_ddl, missing_schemas

    s = get_settings()
    applied = apply_ddl(s.database_url)
    missing = missing_schemas(s.database_url)
    if missing:
        log.error("Schemas still missing after DDL: %s", missing)
        return 1
    log.info("Applied %s; schemas verified", applied)
    return 0


def build_parser() -> argparse.ArgumentParser:
    from pathlib import Path

    from revenueflow.config import PROJECT_ROOT

    parser = argparse.ArgumentParser(prog="revenueflow")
    parser.add_argument("-v", "--verbose", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("acquire", help="Download, verify, and extract the source data").set_defaults(
        func=cmd_acquire
    )
    sub.add_parser("convert", help="Convert the workbook to landing Parquet").set_defaults(
        func=cmd_convert
    )
    p = sub.add_parser("profile", help="Write a profiling report for the landing data")
    p.add_argument("--output", type=Path, default=PROJECT_ROOT / "docs" / "profiling_report.md")
    p.set_defaults(func=cmd_profile)
    sub.add_parser("db-init", help="Apply DDL and verify schemas").set_defaults(func=cmd_db_init)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    try:
        return args.func(args)
    except Exception:
        log.exception("Command %r failed", args.command)
        return 1


if __name__ == "__main__":
    sys.exit(main())
