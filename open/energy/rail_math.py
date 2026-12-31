import bisect

GAP_NS = 200_000_000

def weighted_power(trace, begin, end):
    times, watts = trace
    left = bisect.bisect_right(times, begin) - 1
    right = bisect.bisect_left(times, end)
    if not 0 <= left < right < len(times):
        raise RuntimeError("meter coverage incomplete")
    area = 0.0
    for i in range(left, right):
        a, b = times[i:i+2]
        if not 0 < b-a <= GAP_NS:
            raise RuntimeError("meter gap exceeds 200 ms")
        lo, hi = max(a, begin), min(b, end)
        slope = (watts[i+1] - watts[i]) / (b-a)
        area += (2*watts[i] + slope*(lo+hi-2*a)) * (hi-lo) / 2
    return area / (end-begin)


