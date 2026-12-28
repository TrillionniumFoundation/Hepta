"""Exercise word boundaries, cross-byte carry and split UTF-8 sequences."""
import ctypes as ct
from pathlib import Path
import random
import sys


def verify(path):
    library = ct.CDLL(str(path.resolve()))
    lf, starts = library.count_lf, library.count_starts
    for fn in (lf, starts):
        fn.argtypes = (ct.c_void_p, ct.c_uint64)
        fn.restype = ct.c_uint64

    def check(raw):
        if lf(raw, len(raw)) != raw.count(b"\n"):
            raise AssertionError(("count_lf", raw[:32]))
        expected = sum((v & 192) != 128 for v in raw)
        if starts(raw, len(raw)) != expected:
            raise AssertionError(("count_starts", raw[:32]))

    n = 0
    for i in range(64):
        for value in range(256):
            check(b"\n" * i + bytes([value]) + b"\x80" * (63 - i))
            n += 1
    for x in range(256):
        for y in range(256):
            check(bytes([x, y]) * 33)
            n += 1
    rng = random.Random(0x2401)
    for size in list(range(1025)) + list(range(1048512, 1048577)):
        check(rng.randbytes(size))
        n += 1
    print(path.name, n, "buffers verified")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        raise SystemExit("usage: verify.py SHARED_LIBRARY [SHARED_LIBRARY ...]")
    for filename in sys.argv[1:]:
        verify(Path(filename))
