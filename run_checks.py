"""Run every check of the package. Add --vctk ARCHIVE for the checks on recorded speech."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

root = Path(__file__).resolve().parent
CHECKS = [
    ("scan.py", "--self-test"), ("scan.py",), ("verify.py",),
    ("open/results/check.py",), ("open/results/paper_numbers.py",), ("open/results/network_size.py",), ("open/results/networks.py",),
    ("open/figures/check.py",), ("open/figures/check_paper.py",), ("open/energy/check.py",), ("open/energy/listeners.py",), ("open/reference/release_weights.py",),
    ("open/programs/check.py",), ("open/policy/check.py",), ("open/reference/model_check.py",),
    ("open/poison/check.py",), ("open/theorems/finite_bound.py",), ("open/theorems/energy_bound.py",), ("open/theorems/two_promises.py",), ("open/theorems/check.py",),
]


def run(command):
    start = time.monotonic()
    environment = dict(os.environ, OPENBLAS_NUM_THREADS="2", OMP_NUM_THREADS="2")
    result = subprocess.run([sys.executable, "-B", *map(str, command)], cwd=root, env=environment,
                            text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return command, result.returncode, result.stdout, time.monotonic() - start


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vctk", type=Path, help="VCTK-Corpus-0.92.zip, obtained from its publisher")
    parser.add_argument("--jobs", type=int, default=min(4, os.cpu_count() or 1))
    args = parser.parse_args()
    failed = 0
    with TemporaryDirectory() as directory, ThreadPoolExecutor(args.jobs) as pool:
        batches = [CHECKS]
        if args.vctk:
            pcm = Path(directory) / "prepared"
            batches.append([("open/vectors/prepare.py", args.vctk.resolve(strict=True), pcm)])
            batches.append([("open/benchmarks/cpu/check.py", "--pcm", pcm), ("open/benchmarks/gpu/check.py", pcm),
                            ("open/benchmarks/check.py", "--pcm", pcm)])
        else:
            batches.append([("open/benchmarks/cpu/check.py",), ("open/benchmarks/check.py",)])
        for batch in batches:
            for command, code, output, seconds in pool.map(run, batch):
                name = " ".join(Path(str(part)).name if Path(str(part)).is_absolute() else str(part) for part in command)
                print(f"== {name}: {'PASS' if code == 0 else 'FAIL'} ({seconds:.0f} s)\n{output}", flush=True)
                failed += code != 0
    print("All checks passed" if not failed else f"{failed} checks failed")
    raise SystemExit(failed > 0)


if __name__ == "__main__":
    main()
