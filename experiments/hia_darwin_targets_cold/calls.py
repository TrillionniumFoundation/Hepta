# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Use only the existing fixed arithmetic fixtures and the fully local Mac-hosted command."""
import base64
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import subprocess
from bootstrap import checked, digest, need
from replay import request, IMAGE, TARGETS


def main(exe, prior, fixtures):
    checked(exe, IMAGE)
    subprocess.run(["/usr/bin/codesign", "--verify", "--strict", exe], check=True, timeout=30)
    checked(prior/"apple.py", "89a61b3683f56716b2f57b0ffaba120166e07b2f43fb0ecb74298e36eabe7d9d")
    sys.path.insert(0, str(prior))
    import apple
    bundle = {}
    entries = json.loads(checked(fixtures, "aaaa14e2388cf6309a31bcbf30c2f09fe27406b9bd25f3a073f9ab89f875a110"))
    for n in (9, 18, 108, 128):
        src = entries[str(n)].encode()
        for target in TARGETS[2:4]:
            data = request(exe, target+b"\n"+src)
            bundle[f"fold{n}-{target.decode()}.o"] = base64.b64encode(data).decode("ascii")
    raw = json.dumps(bundle, separators=(",", ":"), sort_keys=True).encode()+b"\n"
    need(digest(raw) == apple.PIN, "every fixed arithmetic object")
    stats = apple.main(raw)
    print(json.dumps(stats, sort_keys=True, indent=2))


if __name__ == "__main__":
    main(*(Path(s).resolve(strict=True) for s in sys.argv[1:]))
