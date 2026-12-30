# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""One-time source composition only. No executable or object code rewriting."""
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = "3ec2ffe4d8daeb070f1f07404ec4a93f28ff25598094e2e5a98cf0cc17f1504c"
SINGLE = "1b87a13a978cbdea9855ef80beda34372999f23b239ad043190d1434f209771e"
COMPILER = "d97a6babfe70282c7f81f38e48fdcc27bac29551364af4b5068aa6c2d8b188ee"
BRK = 0xd4200000 | (86 << 5)


def check(ok, label):
    if not ok:
        raise ValueError(label)


def digest(data):
    return sha256(data).hexdigest()


def read(path, pin):
    data = path.read_bytes()
    check(not path.is_symlink() and digest(data) == pin, path.name)
    return data


def guards(source, index):
    # Change only the constants in the guard emitter. Keep the B.cond to +16
    # and all other PC-relative displacements intact. The rejected edge has
    # three BRK words, with no platform system call.
    label = f"fn f{index}(".encode()
    a, suffix = source.split(label)
    body, b = suffix.split(b"\nend\n", 1)
    for word in (0xd2800ac0, 0xd2800bc8, 0xd4000001):
        old = str(word).encode()
        check(body.count(old) == 1, "guard word")
        body = body.replace(old, str(BRK).encode())
    return a + label + body + b"\nend\n" + b


def mac_source(source, single):
    check(digest(source) == SOURCE and digest(single) == SINGLE, "source identities")
    # For this exact f0 the only f3 call passes base zero and a checked length.
    # Reuse the Darwin single-object header routine with its new function ID.
    header = single[single.index(b"fn f1("):single.index(b"fn f2(")]
    header = header.replace(b"fn f1(", b"fn f4(")
    wrapper = read(HERE/"mach.hepta.inc", "4c78b308eee6a579fc13667ef517d48298cef61b1144fa2ecfb4083b1ae1a0b3")
    blob = source[:source.index(b"fn f3(")] + wrapper + header + source[source.index(b"fn f5("):]
    return guards(blob, 43)
