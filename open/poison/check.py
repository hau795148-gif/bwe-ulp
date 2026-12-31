"""Verify propagated live intervals and poison inactive bins in the C graph."""
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from cone import backward, decode
from intervals import as_set, plan

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "reference"))
from model_check import compile_model, run_model

with TemporaryDirectory() as temporary:
    work = Path(temporary)
    for rate, low, cutoffs in [(16000, 31, (40, 52, 64)), (48000, 41, (85, 128, 256))]:
        binary = work / "poison"
        compile_model(rate, binary, root / f"graph_{rate}.c")
        for program in ("F-D", "F-J"):
            image = root.parent.parent / "weights_and_fits/reference/anchors" / str(rate) / program / "descriptor.bin"
            ops = decode(image)
            for cutoff in cutoffs:
                ranges, features = plan(ops, low, cutoff)
                taint, feature_taint = backward(ops, range(low, cutoff + 1))
                assert all(exact <= as_set(bound) for exact, bound in zip(taint, ranges))
                assert feature_taint <= as_set(features)
                plan_file = work / "plan.txt"
                results = []
                for seed in (0, 1729):
                    plan_file.write_text(str(seed) + "\n" + "".join(
                        f"{lo} {hi}\n" for lo, hi in (bounds or (0, 0) for bounds in (features, *ranges))
                    ))
                    pcm, trace = run_model(binary, rate, program, cutoff, work,
                                           dict(os.environ, GG_PLAN=str(plan_file)))
                    selected = tuple(line for line in trace.splitlines() if line.startswith(
                        ("GG_LIVE_LOGITS,", "LBF_RE_Q23,", "LBF_IM_Q23,")
                    ))
                    assert len(selected) == 3
                    results.append((pcm, selected))
                assert results[0] == results[1], (rate, program, cutoff)
                print(f"{rate} {program} K={cutoff} live taint contained and 0 LSB with poisoning")
