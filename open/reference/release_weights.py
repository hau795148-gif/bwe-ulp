"""Check that the two networks of the package are the networks of the paper."""
import hashlib
from pathlib import Path

root = Path(__file__).resolve().parents[2]
lines = [line.split() for line in (root / "WEIGHTS.sha256").read_text().splitlines()]
assert len(lines) == 8
for digest, name in lines:
    assert hashlib.sha256((root / name).read_bytes()).hexdigest() == digest, name
print("Weights and descriptors of both networks at both rates are those of the paper")
