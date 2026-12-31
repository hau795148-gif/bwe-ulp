"""Check baseline tables and replay the Arm host parity cohort when supplied."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

root = Path(__file__).resolve().parent
arm = root / "arm"

def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--pcm", type=Path, help="Prepared input folder from the vector preparation command")
args = parser.parse_args()
assert len(read(root / "results.csv")) == 70
assert len(read(root / "gpu/results.csv")) == 8
parity = read(arm / "parity.csv")
assert len(parity) == 160 and all(row["max_lsb"] == "0" for row in parity)
assert sum(int(row["samples"]) for row in parity) == 27_852_800
print("Baseline tables: 70 aggregate rows, 8 GPU rows, 160 Arm host parity rows")
if args.pcm:
    pcm = args.pcm.resolve(strict=True)
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        case = work / "cohort"
        case.mkdir()
        shutil.copy2(arm / "cohort.tsv", case)
        (case / "pcm").symlink_to(pcm, target_is_directory=True)
        cases = [(k, r, p) for k in ("o3", "san") for r in (16000, 48000) for p in ("F-D", "F-J")]
        for kind in ("o3", "san"):
            subprocess.run(["bash", str(arm / "build.sh"), str(work / kind), kind], check=True)

        def replay(item):
            kind, rate, program = item
            images = root.parent.parent / "weights_and_fits/reference/anchors" / str(rate) / program
            output = work / f"{kind}_{rate}_{program}"
            output.mkdir()
            subprocess.run(
                [str(work / kind / f"arm_{rate}"), str(case), str(images / "descriptor.bin"),
                 str(images / "rom.bin"), "parity", str(output)],
                env=dict(os.environ, ASAN_OPTIONS="detect_leaks=0"),
                stdout=subprocess.DEVNULL, check=True,
            )
            rows = (arm / f"golden/{rate}_{program}.sha256").read_text().splitlines()
            assert len(rows) == len(list(output.glob("*.pcm"))) == 20
            for line in rows:
                expected, name = line.split()
                assert hashlib.sha256((output / name).read_bytes()).hexdigest() == expected
            return f"{kind} {rate} {program}: 20 exact outputs"

        with ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
            for line in pool.map(replay, cases):
                print(line, flush=True)
