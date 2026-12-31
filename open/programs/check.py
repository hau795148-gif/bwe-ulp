"""Compare the program image digests and lengths to the index."""
import csv
import hashlib
from pathlib import Path

root = Path(__file__).resolve().parents[2] / "weights_and_fits" / Path(__file__).parent.name
with (root / "index.csv").open(newline="") as stream:
    rows = list(csv.DictReader(stream))
assert len({(row["program"], row["rate_hz"]) for row in rows}) == len(rows) == 504
assert len({row["program"] for row in rows}) == 252
for row in rows:
    for field in ("descriptor", "weights"):
        path = root.parent / row[field]
        data = path.read_bytes()
        assert len(data) == int(row[field + "_bytes"])
        assert hashlib.sha256(data).hexdigest() == row[field + "_sha256"]
print("Image digests match for 252 programs at both rates")
