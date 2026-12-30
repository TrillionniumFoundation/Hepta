# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Prepare four fixed macOS arithmetic objects and their iOS device counterparts."""
import base64
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from emit import call, check, digest, IMAGE, TARGETS
from synthetic import program


def bundle(exe):
    check(exe, IMAGE)
    out = {}
    for n in (9, 18, 108, 128):
        for target in TARGETS[2:4]:
            data = call(exe, target.encode()+b"\n"+program(n))
            out[f"fold{n}-{target}.o"] = base64.b64encode(data).decode("ascii")
    return json.dumps(out, separators=(",", ":"), sort_keys=True).encode()+b"\n"


if __name__ == "__main__":
    sys.stdout.buffer.write(bundle(Path(sys.argv[1]).resolve(strict=True)))
