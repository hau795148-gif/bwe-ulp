"""In-process, independent native stream handles over the release ROMs."""
import ctypes as c
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
REF = ROOT.parent.parent.parent / "weights_and_fits/reference/anchors"
ARRAY = np.ctypeslib.ndpointer(dtype=np.int16, ndim=1, flags="C_CONTIGUOUS")

class Native:
    def __init__(self, rate, arm, build):
        self.rate = rate
        self.width = rate // 200
        self.engine = c.CDLL(str(build / f"stream_{rate}.so"))
        self.engine.stream_create.argtypes = [c.c_char_p, c.c_char_p]
        self.engine.stream_create.restype = c.c_void_p
        self.engine.stream_destroy.argtypes = [c.c_void_p]
        self.engine.stream_destroy.restype = None
        self.engine.stream_decode_clip.argtypes = [c.c_void_p, ARRAY, c.c_size_t, ARRAY]
        self.engine.stream_decode_clip.restype = c.c_int
        self.desc = str(REF / str(rate) / arm / "descriptor.bin").encode()
        self.rom = str(REF / str(rate) / arm / "rom.bin").encode()

    def __enter__(self):
        self.handle = self.engine.stream_create(self.desc,self.rom)
        if not self.handle:
            raise RuntimeError("release image load failed")
        return self

    def __exit__(self, *_):
        self.engine.stream_destroy(self.handle)

    def decode(self, pcm):
        hops = pcm.reshape(-1, 40)
        result = np.empty((len(hops),self.width), dtype=np.int16)
        rc = self.engine.stream_decode_clip(self.handle, hops.ravel(), len(hops), result.ravel())
        if rc:
            raise RuntimeError(f"stream decode failed with rc={rc}")
        return result
