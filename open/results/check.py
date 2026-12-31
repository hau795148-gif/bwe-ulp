"""Recompute the quality results of the paper from per-clip scores."""
from collections import defaultdict
import csv
from pathlib import Path

import numpy as np
from scipy import stats

data = Path(__file__).resolve().parents[2] / "weights_and_fits/figures/paper"
METRICS = ("ViSQOL", "LSD log10", "PESQ-WB")


def rows(name):
    with (data / name).open(newline="") as stream:
        return list(csv.DictReader(stream))


def speaker_means(table):
    speakers = defaultdict(list)
    for r in table:
        speakers[r["speaker"]].append([float(r[k]) for k in METRICS])
    return {name: np.mean(value, axis=0) for name, value in speakers.items()}


def interval(difference, tail):
    """Wider bound of the t interval and the bootstrap over speakers."""
    n, mean = len(difference), difference.mean()
    half = stats.t.ppf(1 - tail, n - 1) * difference.std(ddof=1) / n ** 0.5
    draws = np.random.Generator(np.random.PCG64(20261225)).integers(0, n, (200000, n))
    low, high = np.quantile(difference[draws].mean(axis=1), (tail, 1 - tail))
    return mean, min(low, mean - half), max(high, mean + half)


# Equivalence of the policy and the complete band for impaired hearing
inside = cells = 0
worst = {"HASPI": 0.0, "HASQI": 0.0}
for rate in ("16k", "48k"):
    value = {(r["program"], r["profile"], r["clip"], r["arm"]): r for r in rows(f"hearing_metrics_{rate}.csv")}
    arms = sorted({key[3] for key in value} - {"full"})
    policy = [arm for arm in arms if "pol" in arm or "adapt" in arm or "hop" in arm][0]
    for program in ("FD", "FJ"):
        for profile in sorted({key[1] for key in value}):
            keys = sorted(key for key in value if key[0] == program and key[1] == profile and key[3] == "full")
            good = True
            for metric in worst:
                change = np.array([float(value[k[:3] + (policy,)][metric]) - float(value[k][metric]) for k in keys])
                half = stats.t.ppf(1 - 0.05 / 44, len(change) - 1) * change.std(ddof=1) / len(change) ** 0.5
                worst[metric] = max(worst[metric], abs(change.mean()))
                good &= abs(change.mean()) + half < 0.01
            cells += 1
            inside += good
print(f"Hearing metrics: {inside} of {cells} cells equivalent within 0.01")
print("Largest mean change: " + ", ".join(f"{k} {v:.4f}" for k, v in worst.items()))
assert (inside, cells) == (44, 44)
assert round(worst["HASPI"], 4) == 0.0012 and round(worst["HASQI"], 4) == 0.0003

# Unseen corpora: N is Nigerian English, A is Latin American Spanish
holdout = defaultdict(list)
for r in rows("scores_holdout.csv"):
    holdout[r["model"], r["corpus"]].append(r)
scores = {key: speaker_means(table) for key, table in holdout.items()}
assert sum(len(table) for (model, _), table in holdout.items() if model == "large") == 1008
assert [len(scores["large", c]) for c in "NA"] == [31, 64]
printed = {
    "interpolation": ((2.46, 2.33, 3.73), (2.88, 2.45, 4.01)),
    "linear envelope": ((2.96, 1.50, 3.30), (3.45, 1.30, 3.60)),
    "AP-BWE": ((2.88, 1.55, 3.70), (3.13, 1.25, 3.90)),
    "large": ((3.10, 1.09, 3.24), (3.59, 1.17, 3.61)),
}
for model, expected in printed.items():
    for corpus, target in zip("NA", expected):
        mean = np.mean(list(scores[model, corpus].values()), axis=0)
        assert np.all(np.abs(mean - target) < 0.0051), (model, corpus, mean)
        print(f"{model}, {corpus}: ViSQOL {mean[0]:.3f}, LSD {mean[1]:.3f}, PESQ-WB {mean[2]:.3f}")


def compare(left, right, tail):
    assert left.keys() == right.keys()
    return interval(np.array([left[s][0] - right[s][0] for s in sorted(left)]), tail)


# Rule fixed before scoring: two-sided level 0.025 / 52 for each of 52 tests
for corpus, target in (("N", (0.137, 0.075, 0.199)), ("A", (0.147, 0.102, 0.192))):
    result = compare(scores["large", corpus], scores["linear envelope", corpus], 0.0125 / 52)
    assert np.all(np.abs(np.subtract(result, target)) < 0.00051), result
    print("Large network minus linear envelope, {}: {:+.3f} ({:.3f} to {:.3f})".format(corpus, *result))

# Published networks with their official weights
printed = {
    "vmasr_N": (3.03, 1.43, 3.80), "vmasr_A": (3.18, 1.18, 3.99), "vmasr_V": (3.49, 0.89, None),
    "mdctgan_N": (3.08, 1.39, 3.20), "mdctgan_A": (3.45, 1.10, 3.52), "mdctgan_V": (2.82, 1.00, 3.53),
    "nuwave2_N": (2.28, 1.82, 3.24), "nuwave2_A": (2.70, 1.51, 3.23), "nuwave2_V": (2.17, 1.20, 3.03),
}
for name, target in printed.items():
    speakers = speaker_means(r for r in rows(f"scores_{name}.csv") if r["input"] == "shared")
    mean = np.mean(list(speakers.values()), axis=0)
    print(f"{name}: ViSQOL {mean[0]:.3f}, LSD {mean[1]:.3f}, PESQ-WB {mean[2]:.3f}, {len(speakers)} speakers")
    assert all(t is None or abs(m - t) < 0.0056 for m, t in zip(mean, target)), (name, mean)
    if name in ("vmasr_N", "vmasr_A"):
        result = compare(scores["large", name[-1]], speakers, 0.025)
        print("Large network minus VM-ASR, {}: {:+.3f} ({:.3f} to {:.3f})".format(name[-1], *result))
        target = {"N": (0.07, 0.01, 0.13), "A": (0.41, 0.37, 0.46)}[name[-1]]
        assert np.all(np.abs(np.subtract(result, target)) < 0.0056), result

# Changed input conditions
clips = defaultdict(list)
for name in ("changed_input_release.csv", "changed_input_baseline.csv"):
    for r in rows(name):
        clips[r["arm"], r["condition"]].append(float(r["ViSQOL"]))
mean = {key: np.mean(value) for key, value in clips.items()}
large, large_loss = mean["F-D", "telephone"], mean["F-D", "clean"] - mean["F-D", "telephone"]
other, other_loss = mean["AP", "telephone"], mean["AP", "clean"] - mean["AP", "telephone"]
print(f"Telephone filter: large network {large:.2f} (loss {large_loss:.2f}), AP-BWE {other:.2f} (loss {other_loss:.2f})")
assert [round(x, 2) for x in (large, large_loss, other, other_loss)] == [2.58, 0.28, 2.44, 0.73]
