from cone import fused

def union(left, right):
    if left is None:
        return right
    if right is None:
        return left
    return min(left[0], right[0]), max(left[1], right[1])


def nearest_rtl(bin_num, source, full):
    step, remainder = divmod(full - 1, source)
    assert remainder == 0 and step & (step - 1) == 0
    quotient, fraction = divmod(bin_num, step)
    return quotient - (fraction * source < quotient)


def plan(ops, low, cutoff):
    demand = {0: (low, cutoff + 1)}
    ranges = []
    for layer in reversed(ops):
        output = demand.pop(layer.dst, None)
        ranges.append(output)
        if output is None:
            continue
        lo, hi = output
        if layer.op == 1:
            radius = layer.kernel // 2
            inp = max(0, lo - radius), min(layer.li, hi + radius)
        elif layer.op == 2:
            step, remainder = divmod(layer.li - 1, layer.lo)
            assert remainder == 0
            inp = lo * step, hi * step + 1
        elif layer.op in (3, 5):
            inp = (nearest_rtl(lo, layer.li, layer.lo),
                   nearest_rtl(hi - 1, layer.li, layer.lo) + 1)
        else:
            assert layer.op == 4
            inp = output
        demand[layer.src] = union(demand.get(layer.src), inp)
        if layer.half or layer.op == 5:
            demand[layer.skip] = union(demand.get(layer.skip), output)
    assert set(demand) == {3}
    return list(reversed(ranges)), demand[3]


def as_set(interval):
    return set() if interval is None else set(range(*interval))


