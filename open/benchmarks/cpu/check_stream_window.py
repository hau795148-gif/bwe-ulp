import numpy as np

def fixtures():
    rng = np.random.default_rng(20261231)
    yield "one_hop", rng.integers(-32768, 32768, (1,40), dtype=np.int16)
    yield "random", rng.integers(-32768, 32768, (22,40), dtype=np.int16)
    yield "silent", np.zeros((14,40), dtype=np.int16)
    pulse = np.zeros((17,40), dtype=np.int16)
    pulse[0,0], pulse[7,39], pulse[8,0], pulse[-1,-1] = 32767,-32768,32767,-32768
    yield "boundary_pulses", pulse
    alternate = np.tile(np.array([32767,-32768], dtype=np.int16), (15,20))
    yield "alternating_full_scale", alternate
