# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Recover the eleven-module source and the first image with the standard library alone."""
from hashlib import sha256
from pathlib import Path
import sys

IMAGE = "7dc84ddb59c9c7461956937b71e79f6bffb9fe70d35cadc9da452d49a1af2584"
STREAM = "f42080e110e266a785a01cf43ba9a076c94e71246f740eeec7e6bfd297c7b80c"
HERE = Path(__file__).resolve().parent
PATCHES = (
    (0,"route","28e10cc8a4ba9fbdcd17ca21222f439fb395daca1d061f92e367c0444c0efe40"),
    (8,"writer","376b611bedcedd9e2c42e80111b17b387010cc5af284c81a805d2eba152b56c3"),
)
EXTRA = (
    ("driver","3c8d876ffde778b989da80f916df8550fb4e551d788b027e06388f976e8dee2c"),
    ("windows","0d3fb80ea6e1da0cc8049bc9e3c07f9515855ffecda3246ea6497060de4bde9f"),
)


def need(ok,why):
    if not ok:
        raise ValueError(why)


def digest(b):
    return sha256(b).hexdigest()


def pin(path,stamp):
    raw = path.read_bytes()
    need(not path.is_symlink() and digest(raw) == stamp,path)
    return raw


def pieces(root):
    sys.path.insert(0,str(root/"experiments/hia_arm64_cold_start"))
    import seed,source
    units = seed.split(source.assemble(root))
    for i,name,key in PATCHES:
        units[i] = source.apply(units[i],pin(HERE/(name+".patch"),key))
    d = root/"experiments/hia_arm64_runtime_targets"
    units.extend(pin(d/(name+".hepta.inc"),key) for name,key in EXTRA)
    need(len(units) == 11 and all(p.startswith(b"hia-asm.v1 ") and p.endswith(b"\n")
                                 and len(p) <= 1048576 for p in units),"module framing")
    need(1048576 < sum(map(len,units)) <= 4194304,"stream limit")
    need(digest(b"".join(units)) == STREAM,"source identity")
    return units


def build(units):
    import seed
    parsed = list(map(seed.parse,units))
    bodies = list(map(seed.encode,parsed))
    need(sum((len(blob)+8192+65535)&-65536 for blob in bodies) <= 4194304,"staging")
    image = seed.link(bodies,parsed[7],parsed[8])
    return image,bodies


if __name__ == "__main__":
    parts = pieces(Path(sys.argv[1]).resolve(strict=True))
    data = b"".join(parts)
    if sys.argv[2:] == ["--source"]:
        sys.stdout.buffer.write(data)
    elif sys.argv[2:] == ["--seed"]:
        image,_ = build(parts)
        need(digest(image) == IMAGE,"seed")
        sys.stdout.buffer.write(image)
    else:
        raise SystemExit("supply repository root and --source or --seed")
