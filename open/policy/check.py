"""Build the standalone policy replay and check synthetic margin boundaries."""
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parent
with TemporaryDirectory() as directory:
    work = Path(directory)
    shutil.copy2(root / "boundary.py", work)
    subprocess.run(["c++", "-O3", "-shared", "-fPIC", "-std=c++17",
                    str(root / "replay.cpp"), "-o", str(work / "replay.so")], check=True)
    subprocess.run([sys.executable, "-B", "boundary.py"], cwd=work, check=True)

    receipts = [(["predictor_probe.py"], "predictor.expected.json")]
    receipts.extend((["detector_probe.py", f"detector{rate}"], f"detector{rate}.expected.json")
                    for rate in (16, 48))
    for command, expected in receipts:
        observed = subprocess.check_output([sys.executable, "-B", *command], cwd=root)
        assert observed == (root.parents[1] / "weights_and_fits/policy" / expected).read_bytes(), expected
        print(f"Exact integer reference: {expected}")
