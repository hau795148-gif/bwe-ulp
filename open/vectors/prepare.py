"""Prepare the locked speech IDs from a VCTK 0.92 archive supplied locally."""
import argparse
import csv
import hashlib
import io
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent

def prepare(archive, output):
    import numpy as np
    from scipy.signal import cheby1, resample_poly, sosfiltfilt
    import soundfile as sf

    with (ROOT / "cohort.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    filt = cheby1(8, 0.05, 4000, fs=16000, output="sos")
    prepared = []
    with ZipFile(archive) as files:
        for row in rows:
            info = files.getinfo(row["member"])
            assert f"{info.CRC:08x}" == row["crc32"] and info.file_size == int(row["bytes"])
            samples, rate = sf.read(io.BytesIO(files.read(info)), dtype="float64")
            assert rate == 48000 and samples.ndim == 1 and np.isfinite(samples).all()
            ref = resample_poly(samples, 1, 3, window=("kaiser", 5.0), padtype="constant")
            narrow = sosfiltfilt(filt, ref)[::2]
            pcm = np.clip(np.rint(narrow * 32768), -32768, 32767).astype("<i2")
            data = np.pad(pcm, (0, -len(pcm) % 40)).tobytes()
            assert len(pcm) == int(row["samples"])
            assert len(data) == 2 * int(row["padded_samples"])
            assert hashlib.sha256(data).hexdigest() == row["pcm_sha256"], row["clip"]
            prepared.append((row["clip"], data))
    output.mkdir(parents=True, exist_ok=False)
    for clip, data in prepared:
        (output / f"{clip}.pcm").write_bytes(data)
    print(f"Prepared {len(prepared)} clips with exact SHA256")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    prepare(args.archive, args.output)
