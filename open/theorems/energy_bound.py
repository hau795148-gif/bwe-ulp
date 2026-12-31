"""Energy of the checks: every policy with P1 and P2, even one that knows all costs in advance,
spends on average at least q times the energy that a check in every hop would add.

`costs` holds the extra energy of a check in each hop. The best policy is found by dynamic
programming, the policy of the paper by propagating the hops since its last check.
"""
from itertools import product
from pathlib import Path
import random


def best(costs, q, limit):
    value = [0.0] * (limit + 1)
    for cost in reversed(costs):
        check = cost + value[0]
        value = [check if a == limit else min(q * check + (1 - q) * value[a + 1], check) for a in range(limit + 1)]
    return value[0]


def ours(costs, q, limit):
    age, energy = [1.0] + [0.0] * limit, 0.0
    for cost in costs:
        check = sum(p * (1 if a == limit else q) for a, p in enumerate(age))
        energy += check * cost
        age = [check] + [p * (1 - q) for p in age[:-1]]
    return energy


lines, cases = [], 0
for q in (3 / 128, 0.1, 0.3):
    for limit in (1, 2, 5):
        for costs in product((0, 1, 3), repeat=6):
            cases += 1
            low = best(costs, q, limit)
            assert q * sum(costs) - 1e-9 <= low <= ours(costs, q, limit) + 1e-9
lines.append(f"{cases} short cost sequences: no policy below the bound")
random.seed(5)
q, limit, hops = 3 / 128, 62, 6000
rate = q / (1 - (1 - q) ** (limit + 1))
patterns = {
    "equal costs": [1.0] * hops,
    "random costs": [random.random() for _ in range(hops)],
    "bursts": [5.0 if i // 200 % 3 == 0 else 1.0 for i in range(hops)],
    "a free hop in every 20": [float(i % 20 > 0) for i in range(hops)],
    "a free hop in every 62": [float(i % 62 > 0) for i in range(hops)],
}
for name, costs in patterns.items():
    low, own = best(costs, q, limit) / sum(costs), ours(costs, q, limit) / sum(costs)
    assert q - 1e-12 <= low <= own + 1e-12
    lines.append(f"{name}: least share {100 * low:.2f}%, policy of the paper {100 * own:.2f}%")
lines.append(f"Long run: bound {100 * q:.2f}%, policy of the paper {100 * rate:.2f}%")
assert lines == Path(__file__).with_suffix(".expected").read_text().splitlines()
print("\n".join(lines))
