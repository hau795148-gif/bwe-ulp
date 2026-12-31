"""Verify the manifest, package seal and complete inventory."""
import csv
import hashlib
from pathlib import Path
import re

root = Path(__file__).resolve().parent
valid = re.compile(r"[a-f0-9]{64}")

def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else hashlib.sha256(stream.read()).hexdigest()

IGNORED = {".git", "__pycache__"}
paths = [path for path in root.rglob("*") if not IGNORED & set(path.relative_to(root).parts)]
files = {path.relative_to(root).as_posix() for path in paths if path.is_file()}
assert not any(path.is_symlink() for path in paths)
with (root / "MANIFEST.csv").open(newline="") as stream:
    rows = list(csv.DictReader(stream))
assert len({row["file"] for row in rows}) == len(rows)
assert {row["file"] for row in rows} == files - {"MANIFEST.csv", "RESULTS.sha256"}
for row in rows:
    path = root / row["file"]
    assert path.stat().st_size == int(row["bytes"])
    assert digest(path) == row["sha256"], row["file"]
    assert valid.fullmatch(row["receipt_sha256"]), row["file"]
    assert not row["source_sha256"] or valid.fullmatch(row["source_sha256"])
sealed = dict(line.rstrip().split("  ", 1)[::-1]
              for line in (root / "RESULTS.sha256").read_text().splitlines())
assert set(sealed) == files - {"RESULTS.sha256"}
for name, expected in sealed.items():
    assert digest(root / name) == expected, name
print(f"Integrity verified for {len(sealed)} sealed files")
