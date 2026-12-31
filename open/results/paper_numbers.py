"""Recompute the energy, policy and platform numbers printed in the paper."""
import csv
import json
import math
from pathlib import Path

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
printed = {("16000", "F-D"): (498, 12.5), ("16000", "F-J"): (350, 2.9),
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
print("Paper numbers recomputed")
