"""Exact optimization behind Theorem 3: fewest checks on average for every stream length.

P1: at most L ordinary hops between two checks. P2: chance of a check of at least q in every hop.
The best policy is found by dynamic programming over the hops since the last check. The cost is
linear in the chance of a check, so the smallest and the largest permitted value are sufficient.
"""
from fractions import Fraction as F
from pathlib import Path


def run(length, limit, q):
    best = [0 * q] * (limit + 1)
    drawn = [0 * q] * (limit + 1)
    for t in range(1, length + 1):
        best = [1 + best[0] if a == limit else min(q * (1 + best[0]) + (1 - q) * best[a + 1], 1 + best[0])
                for a in range(limit + 1)]
        drawn = [1 + drawn[0] if a == limit else q * (1 + drawn[0]) + (1 - q) * drawn[a + 1]
                 for a in range(limit + 1)]
        yield t, best[0], drawn[0]


lines, cases, gap = [], 0, 0
for limit in (0, 1, 2, 3, 5, 8, 20):
    for q in (F(3, 128), F(1, 16), F(1, 4), F(1, 2), F(9, 10)):
        rate = q / (1 - (1 - q) ** (limit + 1))
        for t, best, drawn in run(60, limit, q):
            cases += 1
            assert best == drawn and rate * (t + 1) - 1 <= best <= rate * (t + limit + 1) - 1, (limit, q, t)
lines.append(f"{cases} cases in exact fractions: the policy of the paper needs the fewest checks")
q, limit = 3 / 128, 62
rate = q / (1 - (1 - q) ** (limit + 1))
for t, best, drawn in run(20_000, limit, q):
    cases += 1
    low = rate * (t + 1) - 1
    assert abs(best - drawn) < 1e-9 and low - 1e-9 <= best <= rate * (t + limit + 1) - 1 + 1e-9, t
    gap = max(gap, best - low)
    if t in (200, 12_000):
        lines.append(f"{t} hops: at least {best:.3f} checks on average, lower bound {low:.3f}")
lines.append(f"Design point, 20000 stream lengths in floating point: largest distance to the lower bound {gap:.3f}")
lines.append(f"{cases} cases, no violation")
assert lines == (Path(__file__).with_suffix(".expected")).read_text().splitlines()
print("\n".join(lines))
