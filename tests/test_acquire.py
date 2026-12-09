import hashlib
import json
import zipfile
from pathlib import Path

import pytest

from revenueflow.acquire import (
    ArchiveContentError,
    ChecksumMismatchError,
    extract_workbook,
    sha256_file,
    verify_or_pin,
)


def make_zip(path: Path, members: dict[str, bytes]) -> Path:
    with zipfile.ZipFile(path, "w") as zf:
        for name, data in members.items():
            zf.writestr(name, data)
    return path


def test_sha256_matches_hashlib(tmp_path: Path):
    f = tmp_path / "f.bin"
    f.write_bytes(b"revenueflow")
    assert sha256_file(f) == hashlib.sha256(b"revenueflow").hexdigest()


def test_first_run_pins_then_verifies(tmp_path: Path):
    archive = make_zip(tmp_path / "a.zip", {"data.xlsx": b"x"})
    manifest = tmp_path / "manifest.json"
    assert verify_or_pin(archive, manifest, "https://example.test/a.zip") == "pinned"
    assert json.loads(manifest.read_text())["sha256"] == sha256_file(archive)
    assert verify_or_pin(archive, manifest, "https://example.test/a.zip") == "verified"


def test_changed_bytes_fail_verification(tmp_path: Path):
    archive = make_zip(tmp_path / "a.zip", {"data.xlsx": b"x"})
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"sha256": "0" * 64}))
    with pytest.raises(ChecksumMismatchError):
        verify_or_pin(archive, manifest, "https://example.test/a.zip")


def test_extracts_single_workbook(tmp_path: Path):
    archive = make_zip(tmp_path / "a.zip", {"nested/data.xlsx": b"x", "README.txt": b"r"})
    out = extract_workbook(archive, tmp_path / "out")
    assert out == tmp_path / "out" / "data.xlsx"
    assert out.read_bytes() == b"x"


def test_path_traversal_member_stays_inside_out_dir(tmp_path: Path):
    archive = make_zip(tmp_path / "a.zip", {"../../evil.xlsx": b"x"})
    out = extract_workbook(archive, tmp_path / "out")
    assert out.parent == tmp_path / "out"


@pytest.mark.parametrize("members", [{"a.txt": b"x"}, {"a.xlsx": b"x", "b.xlsx": b"y"}])
def test_rejects_zero_or_many_workbooks(tmp_path: Path, members):
    archive = make_zip(tmp_path / "a.zip", members)
    with pytest.raises(ArchiveContentError):
        extract_workbook(archive, tmp_path / "out")
