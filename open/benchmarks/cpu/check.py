"""Compile the native CPU stream and check the archived synthetic fixtures."""
import argparse
import csv
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from build_stream import build
from check_stream_window import fixtures
from native import Native

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--pcm", type=Path)
args = parser.parse_args()
with (root / "expected.csv").open(newline="") as stream:
    rows = list(csv.DictReader(stream))

synthetic = dict(fixtures())
checked = 0
with TemporaryDirectory() as temporary:
    work = Path(temporary)
    build(work)
    for rate in (16000, 48000):
        for arm in ("F-D", "F-J"):
            with Native(rate, arm, work) as model:
                for row in rows:
                    if (int(row["rate"]), row["model"]) != (rate, arm):
                        continue
                    fixture = row["fixture"]
                    if fixture in synthetic:
                        pcm = synthetic[fixture]
                    elif args.pcm:
                        pcm = np.fromfile(args.pcm / (fixture + ".pcm"), dtype="<i2")
                    else:
                        continue
                    result = model.decode(pcm)
                    assert result.size == int(row["samples"])
                    assert hashlib.sha256(result.tobytes()).hexdigest() == row["pcm_sha256"], row
                    checked += 1
assert checked == (24 if args.pcm else 20)
print(f"CPU stream: {checked} fixture outputs at 0 LSB")
