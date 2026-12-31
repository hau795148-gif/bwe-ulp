"""Check the release energy normalization and exercise metered rail integration."""
import csv
import math
from pathlib import Path

from rail_math import weighted_power

root = Path(__file__).resolve().parent
with (root / "ablation.csv").open(newline="") as stream:
    rows = list(csv.DictReader(stream))
assert len(rows) == 62
values = {}
for row in rows:
    key = row["rate_hz"], row["program"]
    denom = float(row["full_band_denominator_uJ_per_5ms"])
    assert values.setdefault(key, denom) == denom
    for side in ("lo", "hi"):
        if row[f"percent_of_full_{side}"]:
            assert math.isclose(float(row[f"percent_of_full_{side}"]),
                                100 * float(row[f"energy_{side}_uJ_per_5ms"]) / denom)
assert len(values) == 4
with (root / "comparison.csv").open(newline="") as stream:
    assert len(list(csv.DictReader(stream))) == 18
assert weighted_power(([0, 100_000_000, 200_000_000], [1., 2., 3.]),
                      50_000_000, 150_000_000) == 2.0
print("62 ablation rows, 18 comparison rows, and synthetic rail mean 2 W")

from statistics import mean, stdev
from scipy.stats import t

for session in ("board_B", "board_A"):
    with (root / f"{session}_windows.csv").open(newline="") as stream:
        windows = list(csv.DictReader(stream))
    with (root / f"{session}_contrasts.csv").open(newline="") as stream:
        contrasts = list(csv.DictReader(stream))
    assert len(windows) == 36 and len(contrasts) == 6
    assert all(row["pace"] == "5" and row["missed_slots"] == "0" for row in windows)
    power = {(row["anchor"], row["arm"], int(row["block"])): float(row["mean_mW"])
             for row in windows}
    assert len(power) == len(windows)
    for row in contrasts:
        left, right = row["contrast"].split("-")
        n = int(row["n"])
        differences = [
            1000 * (power[row["anchor"], left, block] - power[row["anchor"], right, block])
            / float(row["hop_rate"])
            for block in range(1, n + 1)
        ]
        average = mean(differences)
        stderr = stdev(differences) / math.sqrt(n)
        assert abs(average - float(row["mean"])) < 0.000051
        for low, high, alpha, tolerance in (
            ("CI95_low", "CI95_high", 0.05, 0.000051),
            ("adjusted_low", "adjusted_high", 0.05 / 24, 1e-6),
        ):
            delta = t.ppf(1 - alpha / 2, n - 1) * stderr
            assert abs(average - delta - float(row[low])) < tolerance, row
            assert abs(average + delta - float(row[high])) < tolerance, row
    print(f"Board {session}: six paired estimates and both intervals reproduced")
