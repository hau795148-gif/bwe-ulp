from fractions import Fraction as F
from itertools import product


def optimal_gap(cap, floor):
    """Maximize the remaining wait over every conditional action at each age."""
    remaining = [F(0)] * (cap + 1)
    remaining[cap] = F(1)
    for age in range(cap - 1, -1, -1):
        remaining[age] = max(
            1 + (1 - hazard) * remaining[age + 1]
            for hazard in (floor, F(1))
        )
    return remaining[0]


def stationary_rate(cap, hazards):
    survival = F(1)
    gap = F(1)
    for hazard in hazards:
        survival *= 1 - hazard
        gap += survival
    assert len(hazards) == cap
    return 1 / gap


for cap in range(9):
    for floor in (F(1, 32), F(3, 128), F(1, 10), F(1, 3), F(3, 4), F(1)):
        formula = floor / (1 - (1 - floor) ** (cap + 1))
        dynamic = 1 / optimal_gap(cap, floor)
        stationary = min(
            stationary_rate(cap, hazards)
            for hazards in product((floor, F(1)), repeat=cap)
        )
        assert dynamic == stationary == formula
        print(f'L={cap} q={floor} DP={dynamic} min_stationary={stationary}')

hops = 48_000
startup = 32
probes = [hop <= startup or hop % startup == 0 for hop in range(1, hops + 1)]
losses = [hop > startup and hop % startup != 0 for hop in range(1, hops + 1)]
flags = sum(probe and loss for probe, loss in zip(probes, losses))
misses = [loss and not probe for probe, loss in zip(probes, losses)]
run = longest = 0
for miss in misses:
    run = run + 1 if miss else 0
    longest = max(longest, run)
assert (sum(misses), sum(probes), flags, longest) == (46_469, 1_531, 0, 31)
print(f'PERIODIC {sum(misses)}/{hops} missed ({100 * sum(misses) / hops:.5f}%) '
      f'{sum(probes)} probes {flags} flags max_run={longest}')

q = F(3, 128)
r = (1 - q) / q
for horizon in range(1, 257):
    probes = horizon - int(horizon >= 33)
    worst_misses = int(horizon >= 33)
    assert worst_misses <= r * (F(probes, 128) + 9)
assert r * 9 == 375 > 1
print(f'CONVERSE h_33=0 max_misses=1 additive_allowance={r * 9}')
price = q / (1 - (1 - q) ** 63)
print(f'L3 PRICE_CHECK_OK cases=54 design_probe_rate={100 * float(price):.8f}%')
