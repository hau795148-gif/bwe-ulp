"""Validate the paper data index and the parseability of each payload."""
import csv
import json
from pathlib import Path
import re

root = Path(__file__).resolve().parents[2] / "weights_and_fits/figures/paper"
with (root / "index.csv").open(newline="") as stream:
    rows = list(csv.DictReader(stream))
assert len({row["file"] for row in rows}) == len(rows)
assert {row["file"] for row in rows} == {path.name for path in root.iterdir()} - {"index.csv"}
assert sum(row["receipt_kind"] == "source snapshot SHA256" for row in rows) == 12
for row in rows:
    assert row["what_it_shows"]
    assert re.fullmatch("[a-f0-9]{64}", row["source_receipt_sha256"])
    path = root / row["file"]
    if path.suffix == ".json":
        assert json.loads(path.read_text())
    else:
        with path.open(newline="") as stream:
            assert list(csv.DictReader(stream))
print(f"Paper data inventory verified for {len(rows)} datasets")
