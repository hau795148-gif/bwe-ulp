"""Derive the energy of every listener from the selected cutoffs and the simulated energy curve."""
import csv
from collections import defaultdict
from pathlib import Path
from statistics import linear_regression, mean

data = Path(__file__).resolve().parents[2] / "weights_and_fits/energy"


def table(name):
    with (data / name).open(newline="") as stream:
        return list(csv.DictReader(stream))


def interpolate(knots, cutoff):
    points = sorted(knots.items())
    for (left, low), (right, high) in zip(points, points[1:]):
        if left <= cutoff <= right:
            return low + (high - low) * (cutoff - left) / (right - left)
    raise ValueError(cutoff)


curves = defaultdict(dict)
extra = {}
for row in table("energy_per_cutoff.csv"):
    key = row["rate_hz"], row["program"]
    curves[key][int(row["K"])] = float(row["ordinary_uJ"])
    extra[key] = float(row["selection_uJ"]), float(row["check_uJ"])

energy = {}
for (rate, program), knots in curves.items():
    if rate == "48000":  # straight line between the simulated cutoffs
        slope, offset = linear_regression(list(knots), list(knots.values()))
        energy[rate, program] = lambda k, m=knots, a=slope, b=offset: m.get(k, a * k + b)
    else:
        energy[rate, program] = lambda k, m=knots: interpolate(m, k)

hops = defaultdict(lambda: defaultdict(dict))
for row in table("selected_cutoffs.csv"):
    hops[row["rate_hz"], row["program"], row["listener"]][row["sound"]][row["K_or_check"]] = int(row["hops"])

rows = {(r["rate_hz"], r["program"], r["listener"], r["mode"]): r for r in table("listeners.csv")}
assert len(rows) == 4 * 11 * 3
worst = 0
for (rate, program, listener, mode), row in rows.items():
    curve, (selection, check) = energy[rate, program], extra[rate, program]
    if mode == "policy" and row["uses"] == "policy":
        value = mean(sum(n * (check if k == "check" else curve(int(k)) + selection) for k, n in sound.items())
                     / sum(sound.values()) for sound in hops[rate, program, listener].values())
    else:  # a fixed cutoff runs without selection and checks
        value = curve(int(row["fixed_K"] if mode != "complete" else row["full_K"]))
    worst = max(worst, abs(value - float(row["wires_only_uJ"])))
    glitch, fill = (mean((float(row[f"{f}_low"]), float(row[f"{f}_high"]))) for f in ("glitch", "fill"))
    assert abs(value * glitch * fill / float(row["energy_uJ"]) - 1) < 1e-3, row
assert worst < 1e-9, worst
print(f"Energy of {len(rows)} combinations derived from the cutoffs, largest difference {worst:.1e} uJ")
