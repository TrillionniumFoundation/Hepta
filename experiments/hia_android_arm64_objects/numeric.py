# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Only the same two fixed arithmetic modules are included in the static QEMU test."""
import json

from inspect_three import need, digest
from android_elf import checked_image


def run(mac, a64, arithmetic, model, proofs, bins, g3, command, out):
    raw, rows = arithmetic.arithmetic()
    case = out/"witness"
    case.mkdir()
    docs, expected, paths = [], [], []
    for key, src in [("arith", raw), ("math", proofs.MATH)]:
        doc = mac.invoke(g3/"frontend", src)
        docs.append(json.loads(doc))
        listing = model.listing(a64, docs[-1])
        text = model.native_body(mac, [listing], case)
        names = listing[2]
        ends = [x[2] for x in names[1:]]+[len(text)]
        syms = [(n, b, p, end-p) for (n, b, p), end in zip(names, ends)]
        obj = mac.invoke(command, doc)
        need(obj == a64.expected(text, syms), "independent arithmetic object")
        path = case/(key+".o")
        path.write_bytes(obj)
        paths.append(path)
        expected.append((text, syms))
    source, n = proofs.harness(docs[0], rows)
    need(digest(source) == "c00e7da67d77185d6ba18de695e573bb120c8ae0ccd875a4fde71fb6069b6bf5", "caller")
    caller = case/"caller.c"
    caller.write_bytes(source)
    image = case/"math"
    cc = bins/"aarch64-linux-android24-clang"
    mac.call([cc, "-std=c11", "-O2", "-fno-builtin", "-fno-lto", "-ffunction-sections",
              "-fdata-sections", "-Wall", "-Wextra", "-Werror", "-static",
              "-Wl,--gc-sections,-z,noexecstack,-z,max-page-size=16384", caller, *paths, "-o", image])
    raw = image.read_bytes()
    checked_image(raw, expected, shared=False)
    mac.call([bins/"llvm-strip", "--strip-debug", image])
    data = image.read_bytes()
    checked = checked_image(data, expected, shared=False)
    return dict(checked, image=digest(data), bytes=len(data), source=digest(source),
                functions=21, normal=n+65536+512+2, skipped=len(rows)-n)
