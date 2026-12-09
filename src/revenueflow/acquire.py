"""Download the source archive, verify its integrity, and extract the workbook.

Integrity model ("trust on first use"):
  * First run: no checksum is pinned yet, so we record the SHA-256 in data_manifest.json.
    You commit that file. We never hard-code a checksum we have not observed ourselves.
  * Every later run: the downloaded bytes must match the pinned checksum, or we stop.
    That catches silent upstream changes and corrupted downloads before they reach the DB.
"""

from __future__ import annotations

import hashlib
import json
import logging
import shutil
import tempfile
import urllib.request
import zipfile
from datetime import UTC, datetime
from pathlib import Path

log = logging.getLogger(__name__)

CHUNK_SIZE = 1024 * 1024


class ChecksumMismatchError(RuntimeError):
    """Downloaded bytes differ from the pinned checksum."""


class ArchiveContentError(RuntimeError):
    """The archive does not contain exactly one .xlsx workbook."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download(url: str, dest: Path, timeout: int = 120) -> Path:
    """Stream to a temp file, then rename. A crash mid-download never leaves a
    half-written file at `dest` that a later step could mistake for a good one."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    log.info("Downloading %s", url)
    with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False, suffix=".part") as tmp:
        tmp_path = Path(tmp.name)
        try:
            with urllib.request.urlopen(url, timeout=timeout) as resp:  # noqa: S310
                shutil.copyfileobj(resp, tmp, CHUNK_SIZE)
        except Exception:
            tmp_path.unlink(missing_ok=True)
            raise
    tmp_path.replace(dest)
    return dest


def load_manifest(manifest_path: Path) -> dict:
    if not manifest_path.exists():
        return {}
    return json.loads(manifest_path.read_text())


def verify_or_pin(archive: Path, manifest_path: Path, source_url: str) -> str:
    """Return 'verified' or 'pinned'. Raise ChecksumMismatchError on mismatch."""
    actual = sha256_file(archive)
    manifest = load_manifest(manifest_path)
    expected = manifest.get("sha256")

    if expected:
        if actual != expected:
            raise ChecksumMismatchError(
                f"{archive.name}: expected sha256 {expected}, got {actual}. "
                "The upstream file changed or the download is corrupt."
            )
        return "verified"

    manifest = {
        "source_url": source_url,
        "archive_name": archive.name,
        "sha256": actual,
        "bytes": archive.stat().st_size,
        "pinned_at_utc": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    log.warning("No checksum was pinned. Pinned %s; commit %s.", actual, manifest_path.name)
    return "pinned"


def extract_workbook(archive: Path, out_dir: Path) -> Path:
    """Extract the single .xlsx member. We write to out_dir/<basename> ourselves rather than
    calling extractall(), so a malicious member name like '../../x' cannot escape out_dir."""
    with zipfile.ZipFile(archive) as zf:
        members = [
            m
            for m in zf.infolist()
            if not m.is_dir()
            and m.filename.lower().endswith(".xlsx")
            and not Path(m.filename).name.startswith("~$")
        ]
        if len(members) != 1:
            names = [m.filename for m in members]
            raise ArchiveContentError(
                f"Expected exactly one .xlsx in {archive.name}, found {names}"
            )
        member = members[0]
        out_dir.mkdir(parents=True, exist_ok=True)
        target = out_dir / Path(member.filename).name
        with zf.open(member) as src, target.open("wb") as dst:
            shutil.copyfileobj(src, dst, CHUNK_SIZE)
    return target


def acquire(source_url: str, download_dir: Path, manifest_path: Path) -> Path:
    archive = download_dir / "online_retail_ii.zip"
    if not archive.exists():
        download(source_url, archive)
    else:
        log.info("Archive already present at %s; re-verifying instead of re-downloading", archive)
    status = verify_or_pin(archive, manifest_path, source_url)
    log.info("Checksum %s", status)
    return extract_workbook(archive, download_dir)
