"""Recompute the entries of Table V that follow from the files of this package.

networks.csv holds the table. Published values are quoted from the source named in its row.
"""
from collections import defaultdict
import csv
from pathlib import Path

root = Path(__file__).resolve().parents[2]
data = root / "weights_and_fits/figures/paper"


def rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def means(table):
    speakers = defaultdict(list)
    for r in table:
        speakers[r["speaker"]].append((float(r["LSD log10"]), float(r["ViSQOL"])))
    each = [[sum(x) / len(value) for x in zip(*value)] for value in speakers.values()]
    return [sum(x) / len(each) for x in zip(*each)]


found = {}
groups = defaultdict(list)
for r in rows(data / "scores_holdout.csv"):
    groups[r["model"], r["corpus"]].append(r)
for (model, corpus), table in groups.items():
    found[model, corpus] = means(table)
for model, key in (("VM-ASR", "vmasr"), ("mdctGAN", "mdctgan"), ("NU-Wave 2", "nuwave2"), ("UDM+", "udm")):
    for corpus in "VNA":
        found[model, corpus] = means(r for r in rows(data / f"scores_{key}_{corpus}.csv") if r["input"] == "shared")
names = {"This work, large network": "large", "This work, small network": "small"}
column = {"V": "VCTK_run_here", "N": "English", "A": "Spanish"}
table = rows(root / "open/results/networks.csv")
assert len(table) == 14
cells = missing = 0
for r in table:
    for corpus, name in column.items():
        printed = [float(r[f"{name}_{metric}"]) if r[f"{name}_{metric}"] else None for metric in ("LSD", "ViSQOL")]
        value = found.get((names.get(r["model"], r["model"]), corpus))
        if value is None:
            missing += printed[0] is not None
            continue
        assert all(abs(a - b) < 0.0056 for a, b in zip(printed, value)), (r["model"], name, printed, value)
        cells += 1
        print(f"{r['model']}, {name}: LSD {value[0]:.3f}, ViSQOL {value[1]:.3f}")
assert (cells, missing) == (18, 3), (cells, missing)
print(f"{cells} pairs of scores recomputed; {missing} pairs on VCTK (both networks and AP-BWE) are given as values only")
