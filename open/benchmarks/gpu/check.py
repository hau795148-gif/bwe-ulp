"""Replay every archived GPU-kernel emulation row, using a host compiler."""
import argparse
import csv
import ctypes
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("pcm", type=Path, help="Prepared input directory")
args = parser.parse_args()
with (root / "expected.csv").open(newline="") as stream:
    rows = list(csv.DictReader(stream))
checked = 0
with TemporaryDirectory() as temporary:
    work = Path(temporary)
    for rate in (16000, 48000):
        shutil.copy2(root / f"kernel{rate}.cu", work)
    subprocess.run([sys.executable, "-B", str(root / "emulate.py")], cwd=work, check=True)
    for rate in (16000, 48000):
        binary = work / f"kernel{rate}.so"
        subprocess.run(["c++", "-O3", "-shared", "-fPIC", str(work / f"cpu{rate}.cpp"),
                        "-o", str(binary)], check=True)
        lib = ctypes.CDLL(str(binary))
        lib.init.argtypes = [ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_int]
        lib.run.argtypes = [ctypes.c_int] * 3 + [ctypes.c_void_p] * 2
        for program in ("F-D", "F-J"):
            images = root.parent.parent.parent / "weights_and_fits/reference/anchors" / str(rate) / program
            desc, rom = ((images / name).read_bytes() for name in ("descriptor.bin", "rom.bin"))
            assert lib.init(desc, len(desc), rom, len(rom)) > 0
            assert lib.resize(1) == 0
            for row in rows:
                if (int(row["rate"]), row["model"]) != (rate, program):
                    continue
                assert hashlib.sha256(desc).hexdigest() == row["descriptor_sha256"]
                assert hashlib.sha256(rom).hexdigest() == row["rom_sha256"]
                pcm = np.fromfile(args.pcm / (row["clip"] + ".pcm"), dtype="<i2").reshape(-1, 40)
                output = np.empty((len(pcm), rate // 200), np.int16)
                scratch = np.empty(rate // 200, np.int16)
                for hop in range(len(pcm) + 1):
                    source = None if hop == len(pcm) else pcm[hop].ctypes.data
                    target = scratch if hop == 0 else output[hop - 1]
                    assert lib.run(1, hop, int(source is None), source, target.ctypes.data) == 0
                assert output.size == int(row["samples"])
                assert hashlib.sha256(output.tobytes()).hexdigest() == row["output_sha256"], row
                checked += 1
            assert lib.resize(0) == 0
assert checked == 80
print("GPU-kernel host emulation: 80 complete clips at 0 LSB")
