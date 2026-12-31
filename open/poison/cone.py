"""Trace structural frequency dependencies through descriptor tensor versions."""
from collections import Counter
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path


class Layer:
    op: int
    half: int
    li: int
    lo: int
    ci: int
    co: int
    kernel: int
    src: int
    dst: int
    skip: int


Layer = dataclass(frozen=True)(Layer)


def decode(path):
    raw = path.read_bytes()
    assert raw[-32:] == bytes(32) and len(raw) % 32 == 0
    result = []
    for start in range(0, len(raw) - 32, 32):
        word = int.from_bytes(raw[start:start+32], "little")
        assert word >> 108 == 0
        result.append(Layer(*(word >> pos & ((1 << width)-1) for pos, width in
            [(0,4), (5,1), (16,9), (25,9), (34,9), (43,9), (52,4), (60,4), (64,4), (68,4)])))
    return result


def verified(path, sha):
    path = Path(path)
    assert hashlib.sha256(path.read_bytes()).hexdigest() == sha, path
    return path


def nearest(output, source, target):
    return output * source // target


def pool_window(output, source, target):
    return range(output * source // target, ((output + 1) * source + target - 1) // target)


def fused(ops):
    return [(x.op, x.src, x.dst, x.kernel) for x in ops] == [
        (2,3,4,0), (4,4,5,5), (5,5,0,0), (1,0,1,1), (2,1,2,0),
        (1,2,0,5), (1,0,1,1), (1,1,0,5), (1,0,2,1), (3,2,1,0), (1,1,0,1)]


def backward(ops, used_logits):
    # Reverse the bank lifetimes. Remove the consumer's destination version
    # before adding input and skip requirements to their older versions.
    demand = {0: set(used_logits)}
    live = [set() for _ in ops]
    for pc in reversed(range(len(ops))):
        layer = ops[pc]
        outputs = demand.pop(layer.dst, set())
        assert all(0 <= b < layer.lo for b in outputs)
        live[pc] = outputs
        if layer.op == 1:
            radius = layer.kernel // 2
            inputs = {i for b in outputs for i in range(max(0,b-radius), min(layer.li,b+radius+1))}
        elif layer.op == 2:
            inputs = {i for b in outputs for i in pool_window(b, layer.li, layer.lo)}
        elif layer.op in (3, 5):
            inputs = {nearest(b, layer.li, layer.lo) for b in outputs}
        else:
            assert layer.op == 4 and layer.li == layer.lo == 32
            # A live band is live in every hop, including the histories used
            # by later hops. All five temporal taps stay inside that band.
            inputs = outputs
        demand.setdefault(layer.src, set()).update(inputs)
        if layer.half or layer.op == 5:
            demand.setdefault(layer.skip, set()).update(outputs)
    assert set(demand) == {3}
    return live, demand[3]


def issued(ops, low, cutoff):
    count = len(ops)
    is_fused = fused(ops)
    if is_fused:
        grid = ops[4].lo
        keep = nearest(cutoff, grid, ops[-1].lo) + 1
        # At Nyquist the controller takes the full-grid route.
        four, two = min(grid, keep+4), min(grid, keep+2)
        bands = (ops[3].lo, grid, grid, grid, grid, grid, grid, grid)
        if cutoff != ops[-1].lo-1:
            bands = (min(ops[3].lo, (four * (ops[3].lo//grid))+1),
                     four, two, two, keep, keep, ops[-1].lo, keep)
        else:
            bands = (*bands[:6], ops[-1].lo, grid)
        result = [set(range(x.lo)) for x in ops[:3]] + [set(range(b)) for b in bands]
        result[-1] = set(range(low+1,cutoff+1))
    else:
        if cutoff == ops[-1].lo-1:
            result = [set(range(x.lo)) for x in ops]
        else:
            result, _ = backward(ops, range(cutoff+1))
            # The generic controller skips this reverse plan for pool and
            # temporal history, and represents computed ranges as prefixes.
            result = [set(range(x.lo)) if i < 2 else set(range(max(v, default=-1)+1))
                      for i, (x,v) in enumerate(zip(ops,result))]
        result[-1] -= set(range(low+1))
    assert len(result) == count
    return result


def physical_logits(outputs, grid, full):
    # One representative full-resolution bin for each distinct native-grid
    # value. HEAD performs the nearest expansion without another NN dot.
    return {min(bin_num for bin_num in outputs
                if nearest(bin_num,grid,full)==cell)
            for cell in {nearest(bin_num,grid,full) for bin_num in outputs}}


def work(ops, positions, is_fused):
    total = Counter()
    for pc, (layer, bins) in enumerate(zip(ops, positions)):
        if is_fused and pc == len(ops)-1:
            bins = physical_logits(bins,ops[9].li,layer.lo)
        c = layer.co // 32 if layer.op == 4 else layer.co
        if layer.op in (1, 4):
            if layer.op == 4:
                terms = 5 * len(bins)
                groups = (layer.co+7)//8 * len(bins) / 32
                total["history_bits"] += len(bins)*c*16*5
            else:
                radius = layer.kernel // 2
                terms = (len(bins) * layer.ci if radius == 0 else
                         sum(min(layer.li,b+radius+1)-max(0,b-radius) for b in bins))
                groups = ((c+7)//8) * len(bins)
            muls = terms*c
            total["dot_products"] += muls
            total["requant_products"] += len(bins)*c
            total["operand_bit_edges"] += 24*muls
            # L3 eight-lane issue equivalents. Actual temporal lanes pack
            # across bands and short final groups cannot save fractional cycles.
            total["dot_issue_equiv"] += terms * groups / len(bins) if bins else 0
        if layer.op == 2:
            total["pool_elements"] += len(bins)*c
            total["pool_adds"] += c * sum(len(pool_window(b,layer.li,layer.lo))-1 for b in bins)
        # Logical 32-bit materialization traffic, not macro capacity.
        if not (is_fused and pc in (2, 9)):
            total["logical_tensor_write_bits"] += len(bins)*c*32
    return total


def feature_signatures(bins, low):
    alias = [i if i<=low else 1+(i-1)%low for i in range(bins)]
    def label(channel, i):
        if channel in (0,1,2,3,4):
            return ("alias", alias[i])
        if channel == 5:
            return ("broadcast", 0)
        if channel == 6:
            return ("constant", i)
        if channel == 7:
            return ("constant", alias[i] % low)
        return ("constant", int(i > (bins-1)//(2 if bins==65 else 6)))
    output = {}
    for c in range(9):
        labels = [label(c,i) for i in range(bins)]
        pools = [tuple(sorted(Counter(labels[i][1] for i in pool_window(b,bins,32)).items()))
                 for b in range(32)]
        output[c] = dict(bin_unique=len(set(labels)), bin_constants=bins if c>=6 else 0,
                         pool_signatures=len(set(pools)), pool_constants=32 if c>=6 else 0)
    return output


