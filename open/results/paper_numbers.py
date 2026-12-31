"""Recompute the energy, policy and platform numbers printed in the paper."""
import csv
import json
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
show("Bound on misses in one hour (%)", round(100 * (1 - draw) / draw * (hops * price / 128 + 9) / hops, 2), 1.04)

# Energy per hop with glitches and metal fill: policy, safe fixed cutoff, complete band
spec = json.loads((paper / "d.json").read_text())["spec"]
printed = {"F-D": ((0.50, 12.3), (1.24, 23.1, 53.9)), "F-J": ((0.35, 3.3), (0.91, 9.6, 33.3))}
for program, (at16, at48) in printed.items():
    for text, target, rate in zip(spec[f"{program} corrected"], (at16, at48), (16, 48)):
        policy, fixed, full = (float(x) for x in text.split("(")[0].split("/"))
        found = (round(policy / 5, 2), round(100 * (1 - policy / fixed), 1), round(100 * (1 - policy / full), 1))
        show(f"{program}, {rate} kHz: mW, saving to fixed, saving to complete band (%)", found[:len(target)], target)

# Policies at 48 kHz, wires only
policies = {(r["rate_kHz"], r["program"], r["arm"]): r for r in table(root / "weights_and_fits/policy/A.csv")
            if r["listener"] == "mean" and r["cutoffs"] == "14" and r["chance_per128"] in ("0", "3")
            and r["forced_gap_hops"] in ("62", "none")}
energy = {key: float(r["energy_uJ_hop"]) for key, r in policies.items()}
for arm, target in (("predictor", 5.18), ("fixed", 6.98), ("last_observed", 6.13)):
    show(f"Large network, {arm} (uJ per hop)", round(energy["48", "FD", arm], 2), target)
for arm, target in (("fixed", (35, 14)), ("fixed_static", (30, 11)), ("last_observed", (18, 7))):
    found = tuple(round(100 * (energy["48", p, arm] / energy["48", p, "predictor"] - 1)) for p in ("FD", "FJ"))
    show(f"Table II, {arm} (%, large and small)", found, target)
for arm, target in (("predictor", (0.64, 0.70)), ("fixed_static", (0.76, 1.05))):
    worst = [float(policies[r, p, arm]["worst_cell_pct"]) for r in ("16", "48") for p in ("FD", "FJ")]
    show(f"Worst miss rate, {arm} (%)", (round(min(worst), 2), round(max(worst), 2)), target)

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
family = table(root / "weights_and_fits/figures/F11.csv")
cells = [r for r in family if r["panel"] == "per_listener"]
worse = sum(float(r["policy_uJ"] or r["adaptive_uJ"]) > float(r["robust_uJ"]) * (1 + 1e-9) for r in cells)
show("Program and listener pairs, pairs above the fixed cutoff", (len(cells), worse), (2772, 17))

# Other platforms at 48 kHz, millijoules per second of audio
platform = json.loads((paper / "plat.json").read_text())["F-D48000"]
own, full = platform["chip"][0], platform["full"][0]
show("Four Arm cores, net of idle (times)", round(platform["arm"][1] / own), 141)
show("Loaded GPU, net of idle (times)", round(platform["gpuN"][1] / own), 50)
single = [r for r in table(root / "open/benchmarks/results.csv") if r["model"] == "F-D" and r["rate"] == "48000"
          and r["platform"] == "KR260 Arm AArch64" and r["threads"] == "1"]
print(f"One Arm core, net of idle (times): {1000 * float(single[0]['J_per_s_audio_net']) / own:.0f}")
assert len(single) == 1 and round(1000 * float(single[0]["J_per_s_audio_net"]) / own) == 135
show("Complete band: one Arm core and GPU (times)",
     (int(1000 * float(single[0]["J_per_s_audio_net"]) / full), round(platform["gpuN"][1] / full)), (62, 23))
print("Paper numbers recomputed")
