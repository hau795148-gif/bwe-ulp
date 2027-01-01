"""Corollary 2: the minimum rate of checks for both promises, r_min = q / (1 - (1 - q)^(L + 1)),
is less than e / (e - 1) times the larger of the rates 1 / (L + 1) and q that each promise requires alone.

The proof is in the paper. This check scans limits and probabilities, including those close to
q = 1 / (L + 1), where the ratio is largest, and confirms the formula by simulation.
"""
import math
import random

bound = math.e / (math.e - 1)


def rate(q, limit):
    return q / -math.expm1((limit + 1) * math.log1p(-q)) if q < 1 else 1.0


largest, pairs = (0, None), 0
for limit in [*range(400), 999, 9999, 99999]:
    near = [f / (limit + 1) for f in (0.5, 0.9, 0.99, 1, 1.01, 1.1, 2)]
    for q in [k / 1000 for k in range(1, 1001)] + [q for q in near if q <= 1]:
        ratio = rate(q, limit) / max(q, 1 / (limit + 1))
        assert 1 - 1e-9 <= ratio < bound, (q, limit, ratio)
        largest, pairs = max(largest, (ratio, (q, limit))), pairs + 1
print(f"{pairs} pairs of q and L: largest ratio {largest[0]:.6f} below {bound:.6f}, at q = {largest[1][0]:.6g}, L = {largest[1][1]}")
q, limit = 3 / 128, 62
print(f"Processor: {100 * rate(q, limit):.2f}% for both, {100 / (limit + 1):.2f}% and {100 * q:.2f}% alone, ratio {rate(q, limit) / q:.2f}")
random.seed(7)
for q, limit in ((3 / 128, 62), (0.1, 9), (0.02, 20)):
    hops, age, checks = 400000, 0, 0
    for _ in range(hops):
        if age == limit or random.random() < q:
            age, checks = 0, checks + 1
        else:
            age += 1
    assert abs(checks / hops / rate(q, limit) - 1) < 0.03
    print(f"Simulation, q = {q:.4f}, L = {limit}: {100 * checks / hops:.2f}%, formula {100 * rate(q, limit):.2f}%")
