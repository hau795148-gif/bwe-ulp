"""Count the weights and the operations of both 48-kHz networks from their descriptors (Table V)."""
from pathlib import Path

root = Path(__file__).resolve().parents[2] / "weights_and_fits/reference/anchors/48000"
printed = {"F-D": (3492, 194976, 0.039), "F-J": (1744, 32672, 0.0065)}
for program, target in printed.items():
    data = (root / program / "descriptor.bin").read_bytes()
    assert len(data) % 32 == 0
    weights = operations = 0
    for start in range(0, len(data), 32):
        word = int.from_bytes(data[start:start + 32], "little")
        op, bins_in, bins_out, channels_in, channels_out, taps = (
            (word >> offset) & ((1 << width) - 1)
            for offset, width in ((0, 4), (16, 9), (25, 9), (34, 9), (43, 9), (52, 4)))
        if op == 4:  # time layer, 32 bands times 9 channels
            weights, operations = weights + channels_out * taps, operations + channels_out * taps
        elif op == 1 and taps == 1:  # channel layer
            weights += channels_in * channels_out
            operations += channels_in * channels_out * bins_out
        elif op == 1:  # band layer, taps outside the grid are omitted
            inside = sum(0 <= b + k - taps // 2 < bins_in for b in range(bins_out) for k in range(taps))
            weights, operations = weights + channels_out * taps, operations + channels_out * inside
    found = weights, operations, float(f"{operations * 200 / 1e9:.2g}")
    assert found == target, (program, found)
    print(f"{program}: {weights} weights, {operations} operations per hop, {found[2]} G per second (complete network)")
