# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Reproduce the extended HIA source using the original authoring pass."""
from hashlib import sha256
from pathlib import Path
import sys


def build(h):
    base = h/"experiments/hia_arm64_leaf"
    if sha256((base/"generate.py").read_bytes()).hexdigest()!="94e77787c227a77c612b5b7f226b03519b71a00a9615ce584ef06e882733a2f6":
        raise ValueError("base")
    sys.path.insert(0,str(base))
    import generate
    op = dict(bic=0x0a200000,orn=0x2a200000,eon=0x4a200000,lslv=0x1ac02000,
              lsrv=0x1ac02400,asrv=0x1ac02800,rorv=0x1ac02c00)
    if op.keys() & generate.OPS.keys():
        raise ValueError("conflict")
    # Three explicit W registers, no flag change. Keep the original grammar.
    generate.OPS.update({k:(3,v) for k,v in op.items()})
    return generate.generate(h)


if __name__=="__main__":
    sys.stdout.buffer.write(build(Path(sys.argv[1]).resolve(strict=True)))
