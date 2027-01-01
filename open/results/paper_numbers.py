"""Recompute the energy, policy and platform numbers printed in the paper."""
import csv
import json
import math
from pathlib import Path
from statistics import linear_regression

root = Path(__file__).resolve().parents[2]
paper = root / "weights_and_fits/figures/paper"


def table(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def show(label, value, printed):
    assert value == printed, (label, value, printed)
    print(f"{label}: {value}")


# Price of the guarantee and the bound for one hour of sound
q, limit = 3 / 128, 62
price = q / (1 - (1 - q) ** (limit + 1))
show("Lowest rate of checks (%)", round(100 * price, 2), 3.02)
show("Longest blind time (s)", round(limit * 0.005, 2), 0.31)
hops = 720_000
draw = (3 * 2**25 - hops) / (2**32 - hops)
checks = 32 + price * (hops - 32 + limit + 1)  # 32 initial checks, then the upper bound of Theorem 3
bound = 100 * (1 - draw) / draw * (checks / 128 + 9) / hops
show("Bound on misses in one hour (%, rounded up)", math.ceil(100 * bound) / 100, 1.05)

# Energy per hop with glitches and metal fill: policy, safe fixed cutoff, complete band
listeners = table(root / "weights_and_fits/energy/listeners.csv")
mean_energy = {}
for r in listeners:
    mean_energy.setdefault((r["rate_hz"], r["program"], r["mode"]), []).append(float(r["energy_uJ"]))
assert all(len(v) == 11 for v in mean_energy.values())
mean_energy = {k: sum(v) / 11 for k, v in mean_energy.items()}
printed = {("16000", "F-D"): (501, 12.5), ("16000", "F-J"): (350, 2.9),
           ("48000", "F-D"): (1255, 22.4, 53.4), ("48000", "F-J"): (913, 9.4, 33.2)}
for (rate, program), target in printed.items():
    policy, fixed, full = (mean_energy[rate, program, mode] for mode in ("policy", "fixed", "complete"))
    found = (round(200 * policy), round(100 * (1 - policy / fixed), 1), round(100 * (1 - policy / full), 1))
    show(f"{program}, {rate} Hz: uW, saving to fixed, saving to complete band (%)", found[:len(target)], target)
own = mean_energy["48000", "F-D", "policy"] / 5  # mW, also mJ per second of audio
saving = [100 * (1 - float(a["energy_uJ"]) / float(b["energy_uJ"])) for a in listeners for b in listeners
          if a["rate_hz"] == b["rate_hz"] == "48000" and a["program"] == b["program"] == "F-D"
          and a["listener"] == b["listener"] and (a["mode"], b["mode"]) == ("policy", "fixed")]
show("Large network, 48 kHz, least and largest saving of a listener (%)", (round(min(saving)), round(max(saving))), (6, 34))

# Policies at 48 kHz, wires only
policies = {(r["rate_kHz"], r["program"], r["arm"]): r for r in table(root / "weights_and_fits/policy/A.csv")
            if r["listener"] == "mean" and r["cutoffs"] == "14" and r["chance_per128"] in ("0", "3")
            and r["forced_gap_hops"] in ("62", "none")}
energy = {key: float(r["energy_uJ_hop"]) for key, r in policies.items()}
for arm, target in (("predictor", 5.23), ("fixed", 6.97), ("last_observed", 6.18)):
    show(f"Large network, {arm} (uJ per hop)", round(energy["48", "FD", arm], 2), target)
for arm, target in (("fixed", (33, 14)), ("fixed_static", (29, 11)), ("last_observed", (18, 6))):
    found = tuple(round(100 * (energy["48", p, arm] / energy["48", p, "predictor"] - 1)) for p in ("FD", "FJ"))
    show(f"Table IV, {arm} (%, large and small)", found, target)
for arm, target in (("predictor", (0.56, 1.12)), ("fixed_static", (0.15, 0.60))):
    worst = [float(policies[r, p, arm]["worst_cell_pct"]) for r in ("16", "48") for p in ("FD", "FJ")]
    show(f"Worst miss rate, {arm} (%)", (round(min(worst), 2), round(max(worst), 2)), target)

wrong = [r for r in table(root / "weights_and_fits/policy/C.csv") if r["arm"] == "wrong_N5"]
initial = [r for r in wrong if r["chance_per128"] == "0" and r["forced_gap_hops"] == "none"]
complete = [r for r in wrong if r["release_point"] == "1"]
worst = [float(r["worst_cell_pct"]) for r in initial]
show("Predictor of another listener, initial checks only, misses (%)", (round(min(worst)), round(max(worst), 1)), (59, 87.8))
show("Longest sequence of misses (hops)", max(int(r["longest_run_hops"]) for r in initial), 1013)
show("Complete policy, worst misses (%) and longest sequence (hops)",
     (round(max(float(r["worst_cell_pct"]) for r in complete), 1), max(int(r["longest_run_hops"]) for r in complete)), (1.8, 62))

# Fixed cutoffs chosen in hindsight with at most the mean miss rate of the policy
same = [r for r in table(root / "weights_and_fits/policy/equal_miss.csv") if (r["kHz"], r["network"]) == ("48", "FD")]
assert len(same) == 11 and all(float(r["fixed_pct"]) <= float(r["policy_pct"]) < float(r["lower_pct"]) for r in same)
show("Large network, 48 kHz, saving at an equal mean miss rate (%)",
     round(100 * (1 - sum(float(r["policy_uJ"]) for r in same) / sum(float(r["fixed_uJ"]) for r in same))), 21)

# Circuit mechanisms, each replaced alone
circuit = table(root / "open/energy/ablation_circuit.csv")
base = {r["program"]: float(r["energy_uJ_per_5ms"]) for r in circuit if r["design"] == "All mechanisms"}
printed = {
    "Live range without its lower limit": (17.8, -0.9), "One clock for all units": (9.7, 13.4),
    "SRAM macros in place of row-gated memories": (8.8, 6.1), "Parameters read in every step": (6.3, 2.3),
    "With divider": (3.3, 4.5), "Wide shared multipliers": (2.8, 1.5),
}
for design, target in printed.items():
    found = {r["program"]: float(r["energy_uJ_per_5ms"]) for r in circuit if r["design"] == design}
    # Energies are stored with four digits, so the last printed digit may differ by rounding.
    change = tuple(100 * (found[p] / base[p] - 1) for p in ("F-D", "F-J"))
    assert all(abs(a - b) < 0.056 for a, b in zip(change, target)), (design, change)
    print(f"{design} (%): {change[0]:+.1f}, {change[1]:+.1f}")

# Program family at 48 kHz
cells = table(root / "weights_and_fits/energy/programs_48kHz.csv")
worse = sum(float(r["policy_uJ"]) > float(r["fixed_uJ"]) * (1 + 1e-9) for r in cells)
show("Program and listener pairs, pairs above the fixed cutoff", (len(cells), worse), (2772, 20))

# Other platforms at 48 kHz, millijoules per second of audio
platform = json.loads((paper / "plat.json").read_text())["F-D48000"]
full = platform["full"][0]
show("Four Arm cores, net of idle (times)", round(platform["arm"][1] / own), 139)
show("Loaded GPU, net of idle (times)", round(platform["gpuN"][1] / own), 50)
single = [r for r in table(root / "open/benchmarks/results.csv") if r["model"] == "F-D" and r["rate"] == "48000"
          and r["platform"] == "KR260 Arm AArch64" and r["threads"] == "1"]
print(f"One Arm core, net of idle (times): {1000 * float(single[0]['J_per_s_audio_net']) / own:.0f}")
assert len(single) == 1 and round(1000 * float(single[0]["J_per_s_audio_net"]) / own) == 134
show("Complete band: one Arm core and GPU (times)",
     (int(1000 * float(single[0]["J_per_s_audio_net"]) / full), round(platform["gpuN"][1] / full)), (62, 23))
# Table VI: energy per output sample and the projections to 28 nm (energy linear, area quadratic in the node)
lowest = {}


def half(text):  # half a unit of the last printed digit
    return 0.5 * 10 ** -len(text.partition(".")[2]) + 1e-9


for r in table(root / "open/energy/processors.csv"):
    shrink = 28 / float(r["Technology_nm"])
    area = float(r["Area_mm2"]) * shrink ** 2
    assert abs(area - float(r["Area_at_28_nm_mm2"])) <= half(r["Area_at_28_nm_mm2"]) + half(r["Area_mm2"]) * shrink ** 2, r["work"]
    if r["Energy_per_sample_nJ"]:
        power, spread = float(r["Power_mW"]), half(r["Power_mW"])
        if r["work"].startswith("This work"):  # unrounded value of the large network
            power = mean_energy[r["work"][10:12] + "000", "F-D", "policy"] / 5
            assert abs(power - float(r["Power_mW"])) <= spread
            spread = 0
        rate = float(r["Audio_rate_kHz"])
        sample, scaled = 1000 * power / rate, 1000 * power / rate * shrink
        for value, text, factor in ((sample, r["Energy_per_sample_nJ"], 1), (scaled, r["Projected_to_28_nm_nJ"], shrink)):
            assert abs(value - float(text)) <= half(text) + 1000 * spread / rate * factor, (r["work"], value, text)
        lowest[r["work"]] = sample, scaled
        print(f"{r['work']}: {sample:.1f} nJ per output sample, {scaled:.1f} nJ at 28 nm, {area:.2f} mm2 at 28 nm")
ours = [value for work, value in lowest.items() if work.startswith("This work")]
digital = 1000 * 0.62 / 16  # digital part of TCAS-II'26 alone
others = [value for work, value in lowest.items() if not work.startswith("This work")] + [(digital, digital * 28 / 65)]
assert len(ours) == 2 and max(v[0] for v in ours) < min(v[0] for v in others)
ratio = min(v[1] for v in others) / max(v[1] for v in ours)
show("Energy at 28 nm, next entry over ours (times, rounded down)", math.floor(10 * ratio) / 10, 2.4)
# Energy per input sample (8 kHz)
show("Large network, energy per input sample, 16 and 48 kHz (nJ)",
     tuple(round(1000 * mean_energy[rate, "F-D", "policy"] / 5 / 8) for rate in ("16000", "48000")), (63, 157))

# The policy in the cases where the processor uses the fixed cutoff
mean = lambda values: sum(values) / len(values)
factor = lambda r: mean([float(r["glitch_low"]), float(r["glitch_high"])]) * mean([float(r["fill_low"]), float(r["fill_high"])])
curve, extra = {}, {}
for r in table(root / "weights_and_fits/energy/energy_per_cutoff.csv"):
    curve.setdefault((r["rate_hz"], r["program"]), {})[int(r["K"])] = float(r["ordinary_uJ"])
    extra[r["rate_hz"], r["program"]] = float(r["selection_uJ"]), float(r["check_uJ"])


def ordinary(rate, program, k):
    knots = sorted(curve[rate, program].items())
    if rate == "48000" and k not in curve[rate, program]:  # straight line, as in open/energy/listeners.py
        slope, offset = linear_regression(*zip(*knots))
        return slope * k + offset
    return next((low + (high - low) * (k - a) / (b - a) for (a, low), (b, high) in zip(knots, knots[1:]) if a <= k <= b))


chosen = {}
for r in table(root / "weights_and_fits/energy/selected_cutoffs.csv"):
    chosen.setdefault((r["rate_hz"], r["program"], r["listener"]), {}).setdefault(r["sound"], []).append((r["K_or_check"], int(r["hops"])))
change = []
for r in listeners:
    if r["mode"] != "policy" or r["uses"] == "policy":
        continue
    rate, program = r["rate_hz"], r["program"]
    selection, check = extra[rate, program]
    wires = mean([sum(n * (check if k == "check" else ordinary(rate, program, int(k)) + selection) for k, n in sound)
                  / sum(n for _, n in sound) for sound in chosen[rate, program, r["listener"]].values()])
    active = next(x for x in listeners if (x["rate_hz"], x["program"], x["uses"]) == (rate, program, "policy"))
    change.append(100 * (wires * factor(active) / float(r["energy_uJ"]) - 1))
show("Policy in the cases with the fixed cutoff (number, least and largest change in %)",
     (len(change), round(min(change), 1), round(max(change), 1)), (5, -1.2, 4.3))

# Price of the checks, wires only
steps = {(r["rate_hz"], r["program"], r["step"]): float(r["wires_only_uJ"])
         for r in table(root / "weights_and_fits/energy/policy_steps.csv")}
kept = []
for rate, program in curve:
    wires = {mode: mean([float(r["wires_only_uJ"]) for r in listeners if (r["rate_hz"], r["program"], r["mode"]) == (rate, program, mode)])
             for mode in ("complete", "fixed", "policy")}
    for mode, step in (("complete", "complete band"), ("fixed", "fixed cutoff"), ("policy", "plus predictor")):
        assert abs(wires[mode] - steps[rate, program, step]) < 1e-9, (rate, program, step)
    saved = steps[rate, program, "complete band"] - steps[rate, program, "cutoff per hop"]
    price = steps[rate, program, "plus checks"] - steps[rate, program, "cutoff per hop"]
    kept.append(100 * (1 - price / saved))
show("Saving against the complete band that the checks leave, least of four (%)", math.floor(10 * min(kept)) / 10, 96.6)

# Fig. 23: ratios to the processor with the policy, net of idle power
ratios = json.loads((paper / "plat.json").read_text())
for key, rate, program, target in (("F-D48000", "48000", "F-D", (18000, 2300, 139, 50, 2.1)),
                                   ("F-J16000", "16000", "F-J", (60000, 756, 49, 32, 1.04))):
    base = mean_energy[rate, program, "policy"] / 5
    raw = [min(ratios[key][name]) / base for name in ("gpu1", "i9", "arm", "gpuN")]
    digits = lambda v: round(v, -3) if v >= 10000 else round(v, -2) if v >= 1000 else round(v)
    own_ratio = mean_energy[rate, program, "complete"] / mean_energy[rate, program, "policy"]
    show(f"Fig. 23, {key}", (*map(digits, raw), round(own_ratio, 1 if own_ratio > 2 else 2)), target)

# Replays of the routed netlists with the policy active
runs = table(root / "open/results/netlist_runs.csv")
total = lambda name: sum(int(r[name]) for r in runs)
show("Netlist replays: runs, samples, decisions, wrong", (total("runs"), total("output_samples"), total("decisions"),
     total("wrong_samples") + total("wrong_decisions")), (8, 542400, 3472, 0))
# Fig. 5(c): share of the ideal saving against the fixed cutoff
selection = {tuple(r[:4]): r[4] for r in json.loads((paper / "pol.json").read_text())["A"]}
share = {}
for rate, program in ((48, "FD"), (48, "FJ"), (16, "FD"), (16, "FJ")):
    e = {arm: selection[rate, program, arm, "mean"] for arm in ("fixed", "ideal", "predictor", "last_observed", "level")}
    share[rate, program] = tuple(round(100 * (e["fixed"] - value) / (e["fixed"] - e["ideal"]))
                                 for value in (min(e["last_observed"], e["level"]), e["predictor"]))
show("Fig. 5(c), best simple rule and predictor (%)", tuple(share.values()), ((31, 69), (34, 65), (32, 59), (29, 49)))

# Table II and Fig. 15(c): the block summary agrees with the energy per listener
summary = json.loads((paper / "d.json").read_text())
show("Power from the summary, large and small network at 16 kHz, then 48 kHz (uW)",
     tuple(round(float(summary["spec"][f"{program} corrected"][column].split(" / ")[0]) * 200)
           for column in (0, 1) for program in ("F-D", "F-J")), (501, 350, 1255, 913))
show("Fig. 15(c), ordinary and check hop at 16 kHz, then 48 kHz (uJ)",
     tuple(round(sum(float(row[key]) for row in summary["blk"] if row["kHz"] == rate), 1)
           for rate in ("16", "48") for key in ("ordinary_total_uJ", "probe_total_uJ")), (2.1, 2.4, 6.8, 11.3))

print("Paper numbers recomputed")
