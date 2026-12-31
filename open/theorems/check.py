"""Run the numerical theorem checks in parallel and compare their printed receipts."""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parent
environment = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
cases = [
    (("price.py",), "price.expected"),
    (("thm41.py",), "thm41.expected"),
    (("thm42.py",), "THM42.txt"),
]
cases.extend(
    (("thm43.py", *file.stem.split("_")), file.relative_to(root))
    for file in sorted((root / "expected").glob("*.txt"))
)


def run(case):
    return subprocess.check_output([sys.executable, "-B", *case[0]], cwd=root, env=environment, text=True)


with ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
    for (args, expected), observed in zip(cases, pool.map(run, cases)):
        assert observed.strip() == (root / expected).read_text().strip(), args
        print(f"Exact receipt: {' '.join(args)}", flush=True)
