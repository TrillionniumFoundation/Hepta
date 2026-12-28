"""Exercise the installed HIA frame producer against a separate binary oracle."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys

CHUNK = 524288
MAXIMUM = 67108864
NAMES = b"hia-compiler hia-mcp-service hia-native hia-pack hia-planner hia-release hia-select hia-writer".split()
SIZES = [64]*8
HEADER = b"HIAREL01" + struct.pack("<QQ", 8, 0)
OVERHEAD = len(HEADER) + sum(24+len(n) for n in NAMES)
PREFIX = b"\x7fELF\x02\x01\x01"


def frame(index=0, offset=0, sizes=SIZES, data=PREFIX + bytes(57)):
    words = [index, offset, *sizes]
    return "".join(f"{k:08d}" for k in words).encode() + data


def run(path):
    def pin():
        if sha256(path.read_bytes()).hexdigest() != "145215e3d7fd9eb9f4df4f3a9145c17775de2ad84df85c97b7d15bdd669dc399":
            raise ValueError("unexpected packer")
    pin()
    good = {}
    for index, name in enumerate(NAMES):
        for n in (64, 65, 71, 72, CHUNK-1, CHUNK, CHUNK+1, CHUNK+7, 2*CHUNK):
            sizes = SIZES.copy()
            sizes[index] = n
            data = (PREFIX + bytes(range(256)) * (n//256+1))[:n]
            for off in range(0, n, CHUNK):
                raw = data[off:off+CHUNK]
                header = HEADER if not index and not off else b""
                member = b"" if off else struct.pack("<QQQ", len(name), 0o500, n) + name
                good[f"{index}-{n}-{off}"] = (frame(index, off, sizes, raw), header+member+raw)
    end = MAXIMUM - OVERHEAD - 7*64
    good["limit"] = (frame(sizes=[64, end] + [64]*6), HEADER+struct.pack("<QQQ", len(NAMES[0]), 0o500, 64)+NAMES[0]+frame()[80:])
    bad = {"empty": b"", "short": frame()[:80], "prefix": frame()[:79],
           "role": frame(8), "negative": frame(-1), "end": frame(0, CHUNK),
           "unaligned": frame(0, 1, [65]+[64]*7), "large": frame(0, 99999999),
           "missing": frame()[:-1], "extra": frame()+b"0", "magic": frame(data=bytes(64)),
           "class": frame(data=PREFIX[:4]+b"\x01"+PREFIX[5:]+bytes(57)),
           "capacity": frame(sizes=[64, end+1]+[64]*6),
           "oversize": frame(data=PREFIX + bytes(CHUNK-6)),
           "short-body": frame(sizes=[CHUNK+1]+[64]*7),
           "short-tail": frame(0, CHUNK, [CHUNK+65]+[64]*7),
           "long-tail": frame(0, CHUNK, [CHUNK+63]+[64]*7)}
    for i in range(10):
        at = i*8+7
        bad["digit-"+str(i)] = frame()[:at]+b":" + frame()[at+1:]
    for i in range(8):
        for size in (0, 63, MAXIMUM+1):
            sizes = SIZES.copy()
            sizes[i] = size
            bad[f"size-{i}-{size}"] = frame(sizes=sizes)
    log = sha256()
    for label, (data, expected) in list(good.items()) + [(k, (v, b"")) for k, v in bad.items()]:
        child = subprocess.run([path], capture_output=True, input=data, timeout=20)
        if child.stderr or child.returncode != (0 if expected else 2) or child.stdout != expected:
            raise ValueError((label, child.returncode, len(child.stdout), len(expected)))
        log.update(label.encode() + bytes([child.returncode]) + sha256(data).digest() + sha256(child.stdout).digest())
    pin()
    return dict(positive=len(good), refused=len(bad), transcript=log.hexdigest(),
                source=sha256(Path(__file__).read_bytes()).hexdigest(), overhead=OVERHEAD)


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve()), sort_keys=True))
