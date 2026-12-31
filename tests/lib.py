"""ctypes access to the engine (build tests/shim.cpp into build/tmp/shim.dll first: python tests/test.py does it)."""
import ctypes as C
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import spec                     # noqa: E402
from programs import PROGRAMS   # noqa: E402

SR = 44100
lib = C.CDLL(str(ROOT / 'build' / 'tmp' / 'shim.dll'))
lib.cz_new.restype = C.c_void_p
lib.cz_new.argtypes = [C.c_double]
for n, a in (('cz_del', []), ('cz_set', [C.c_int, C.c_float]), ('cz_program', [C.c_int]), ('cz_reset', []),
             ('cz_on', [C.c_int, C.c_float]), ('cz_off', [C.c_int]), ('cz_ctl', [C.c_int, C.c_float]),
             ('cz_run', [C.c_void_p, C.c_void_p, C.c_int]), ('cz_peek', [C.c_int])):
    getattr(lib, n).argtypes = [C.c_void_p] + a
lib.cz_peek.restype = C.c_float
lib.cz_index.argtypes = [C.c_char_p]


class Syn:
    def __init__(self, sr=SR, program=0, **kw):
        self.sr = sr
        self.h = lib.cz_new(sr)
        lib.cz_program(self.h, program)
        self.set(**kw)
        lib.cz_reset(self.h)

    def __del__(self):
        lib.cz_del(self.h)

    def set(self, **kw):
        for k, v in kw.items():
            lib.cz_set(self.h, lib.cz_index(k.encode()), spec.value(k, v))

    def on(self, *notes, vel=0.8):
        for n in notes:
            lib.cz_on(self.h, n, vel)

    def off(self, *notes):
        for n in notes:
            lib.cz_off(self.h, n)

    def peek(self, what):
        return lib.cz_peek(self.h, what)

    def run(self, seconds, block=128):
        n = int(seconds * self.sr)
        l = np.zeros(n, np.float32)
        r = np.zeros(n, np.float32)
        for i in range(0, n, block):
            m = min(block, n - i)
            lib.cz_run(self.h, l[i:].ctypes.data, r[i:].ctypes.data, m)
        return l.astype(float), r.astype(float)


def loud(x, sr=SR):
    """Loudest 400 ms, dBFS."""
    w = int(0.4 * sr)
    c = np.concatenate([[0], np.cumsum(x * x)])
    if len(x) <= w:
        return 10 * np.log10(np.mean(x * x) + 1e-12)
    return 10 * np.log10(np.max(c[w:] - c[:-w]) / w + 1e-12)


def db(x):
    return 20 * np.log10(np.abs(x) + 1e-12)
