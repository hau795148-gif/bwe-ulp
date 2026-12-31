"""Build each integer reference and compare its synthetic PCM with fixed digests."""
import csv
import hashlib
import os
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
RATES = {
    16000: ("native16/native_static.c", "native16/native_graph.c", 64),
    48000: ("v7k48/v7k_static.c", "v7k48/dr_v5_isa_stage_visibility_variant_0.c", 256),
}

def vector():
    return struct.pack("<400h", *(((i * 2767 + i * i * 21) % 24001) - 12000 for i in range(400)))

def compile_model(rate, binary, graph=None):
    front, default_graph, _ = RATES[rate]
    subprocess.run(
        [os.environ.get("CC", "cc"), "-O2", "-std=c99", "-Wno-deprecated-declarations",
         "-I", str(ROOT / "common"), "-I", str(ROOT / front).rsplit("/", 1)[0],
         str(ROOT / front), str(graph or ROOT / default_graph), "-lcrypto", "-o", str(binary)],
        check=True,
    )

def run_model(binary, rate, program, cutoff, work, env=None):
    source, output, trace = (work / name for name in ("input.pcm", "output.pcm", "stages.csv"))
    fixture = (ROOT.parent / "vectors/synthetic_pcm8.bin").read_bytes()
    assert fixture == vector()
    source.write_bytes(fixture)
    image = ROOT.parent.parent / "weights_and_fits/reference/anchors" / str(rate) / program
    subprocess.run(
        [str(binary), str(source), str(output), str(trace), str(image / "descriptor.bin"),
         str(image / "rom.bin"), "no_l4", str(cutoff)],
        stdout=subprocess.DEVNULL, env=env, check=True,
    )
    return output.read_bytes(), trace.read_text()

def main():
    with (ROOT / "expected.csv").open(newline="") as stream:
        expected = {(int(row["rate"]), row["program"]): row["pcm_sha256"]
                    for row in csv.DictReader(stream)}
    assert set(expected) == {(rate, program) for rate in RATES for program in ("F-D", "F-J")}
    with TemporaryDirectory() as directory:
        work = Path(directory)
        for rate, (_, _, cutoff) in RATES.items():
            binary = work / "reference"
            compile_model(rate, binary)
            for program in ("F-D", "F-J"):
                pcm, _ = run_model(binary, rate, program, cutoff, work)
                assert len(pcm) == 400 * (rate // 8000) * 2
                assert hashlib.sha256(pcm).hexdigest() == expected[rate, program]
                print(f"{rate} {program} {len(pcm) // 2} exact PCM samples")

if __name__ == "__main__":
    main()
