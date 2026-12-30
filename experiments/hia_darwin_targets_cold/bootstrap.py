# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Generate the initial unsigned Mach-O from the fixed HIA stream, without old objects."""
from hashlib import sha256
from pathlib import Path
import re
from struct import iter_unpack, pack, pack_into, unpack_from
import sys

SEED = "1803f8c4f58de534baa7380369a55f3c7ed494dd5f0e8a560e8c85d9dd100ebf"
STREAM = "d319d82260a92d09d861cd89f6919499bdbc1f74dbdaee949d99cc02d79ef3a1"
IMAGE = "3580638a0dcf7667db3e2e5a05cd99d4d5a358d1775f5f08df8c2da79aab5b0d"
FIRST = 16384+295*4
MI = 1 << 20


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def checked(file, stamp):
    data = file.read_bytes()
    need(digest(data) == stamp, file.name)
    return data


def checked_zip(a, b, *, strict):
    # Darwin's built-in Python 3.9 lacks zip(strict=True).
    need(strict and len(a) == len(b), "evaluation arity")
    return zip(a, b)


def load(path):
    checked(path/"seed.py", SEED)
    sys.path.insert(0, str(path))
    import seed
    if sys.version_info < (3, 10):
        seed.zip = checked_zip
    return seed


def safe_host_code(code):
    # Only compiler-module guard sequences are retargeted. Emitted Linux
    # program instructions continue to use the Linux ABI.
    guard = pack("<III", 0xd2800ac0, 0xd2800bc8, 0xd4000001)
    stop = pack("<III", *[0xd4200ac0]*3)
    for m in re.finditer(re.escape(guard), code):
        pos = m.start()
        need(pos >= 4 and not pos % 4 and unpack_from("<I", code, pos-4)[0] & 0xfffffff0 == 0x54000080,
             "guard shape")
    result = code.replace(guard, stop)
    need(not any(v & 0xffe0001f == 0xd4000001 for v, in iter_unpack("<I", result)), "host svc")
    return result


def assemble(seed, raw):
    parts = re.split(rb"(?<=\n)(?=hia-asm\.v1 )", raw)
    need(len(parts) == 11 and raw.endswith(b"\n") and max(map(len, parts)) <= MI, "framing")
    units = [seed.parse(src) for src in parts]
    bodies = [safe_host_code(seed.encode(u)) for u in units]
    need(sum((len(code)+8192+65535) & -65536 for code in bodies) <= 4*MI, "module storage")
    dest, offsets = bytearray(4*MI), bytearray(4*MI)
    pos = FIRST
    for i, data in enumerate(bodies):
        pack_into("<Q", offsets, i*8, pos)
        dest[pos:pos+len(data)] = data
        pos += len(data)
    need(pos <= 0x340000-64, "text capacity")
    # Execute only the HIA writer's fixed, finite final-layout procedure.
    n = seed.evaluator(units[8])("f6", [dest, offsets, pos])
    need(pos < n <= 4*MI, "image length")
    return bytes(dest[:n]), bodies


if __name__ == "__main__":
    engine = load(Path(sys.argv[1]).resolve(strict=True))
    image, _ = assemble(engine, checked(Path(sys.argv[2]), STREAM))
    need(digest(image) == IMAGE, "cold seed image")
    sys.stdout.buffer.write(image)
