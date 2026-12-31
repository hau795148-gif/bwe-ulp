"""Read every bundled figure table and report row counts."""
import csv
import gzip
from pathlib import Path

open_tables = Path(__file__).resolve().parent
study_tables = open_tables.parents[1] / "weights_and_fits/figures"
tables = sorted(path for folder in (open_tables, study_tables)
                for pattern in ("*.csv", "*.csv.gz") for path in folder.glob(pattern))
assert len({path.name for path in tables}) == len(tables)
assert len(tables) == 18
for path in tables:
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", newline="") as stream:
        rows = csv.reader(stream)
        header = next(rows)
        count = 0
        for row in rows:
            assert len(row) == len(header), (path.name, count + 2)
            count += 1
    assert count > 0
    print(f"{path.name}: {count} rows")
