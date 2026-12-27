"""Only public, synthetic bit patterns and the two pinned ELF builds are admitted."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct
import sys

PINS = {"gnu":"3507d518815d36aaab6ef3b9665a90a726b9d5ed0d41040dac27bcab1b1081fb",
        "both":"84fe2ec9f9b0bb6ff7cd4d65581cebfe2fea73a799b3f25dcba43d744618ee4a"}


def fixture():
    header = bytes((7 + i*127) & 255 for i in range(480))
    expected = b"".join(struct.pack("<d", (i-73)/16) for i in range(147))
    after = b"".join(struct.pack("<d", (3*i+1)/8) for i in range(147))
    src = header + expected
    yield "forward", src, expected, after, 0, header+after
    yield "inverse", header+after, after, expected, 0, src
    yield "same", src, expected, expected, 0, src
    for pos in range(147):
        lo = pos*8
        change = expected[:lo] + bytes([1 ^ expected[lo]]) + expected[lo+1:]
        yield "mismatch", src, change, after, 2, src
        for word in (0, 1<<63, 1, 0x7fefffffffffffff, 0xffefffffffffffff):
            variant = after[:lo]+struct.pack("<Q", word)+after[lo+8:]
            yield "finite", src, expected, variant, 0, header+variant
            yield "restore", header+variant, variant, expected, 0, src
        for word in (0x7ff0000000000000,0xfff0000000000000,0x7ff8000000000001,0xfff0000000000001):
            variant = after[:lo]+struct.pack("<Q", word)+after[lo+8:]
            yield "nonfinite_new", src, expected, variant, 3, src
            yield "nonfinite_old", header+variant, variant, expected, 3, header+variant
    for n in (0,480,1655,1657):
        variant = (src+b"x")[:n]
        yield "length", variant, expected, after, (1<<32 if n>1656 else 1), variant
    for n in (0,1175,1177):
        yield "length", src, (expected+b"x")[:n], after, 1, src
        yield "length", src, expected, (after+b"x")[:n], 1, src


def main(runtime, library, version):
    root = Path(runtime).resolve(strict=True)
    loader = root/"native_parameter_transaction.py"
    assert hashlib.sha256(loader.read_bytes()).hexdigest()=="f2b278613358715b8585a97a8a86a67479a24021f6603dc70ee0eca461ab4bf2"
    sys.path.insert(0, str(root))
    from native_parameter_transaction import NativeParameterTransaction
    counts, codes, trace = Counter(), Counter(), hashlib.sha256()
    with NativeParameterTransaction(library, PINS[version]) as entry:
        for name, start, old, new, expected, final in fixture():
            buf = bytearray(start)
            code = entry.apply(buf, old, new)
            assert code == expected and bytes(buf) == final, (name, code, expected)
            if code:
                assert bytes(buf) == start
            counts[name] += 1
            codes[code] += 1
            trace.update(struct.pack("<4Q",len(buf),len(old),len(new),code))
            trace.update(start+old+new+buf)
        assert sum(counts.values()) == entry.calls
    print(json.dumps(dict(calls=sum(counts.values()),groups=counts,statuses=codes,
                          transcript=trace.hexdigest(),synthetic=True),sort_keys=True))


if __name__ == "__main__":
    if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise SystemExit("use -I -S -B")
    main(*sys.argv[1:])
