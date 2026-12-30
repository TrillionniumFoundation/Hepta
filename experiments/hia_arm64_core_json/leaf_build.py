# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Build and check both numeric adapters in a separate model process."""
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compile_filters import pin, digest, need, arm, save, layout4
from numeric import RAW, EXE, SIMPLE, BEFORE


def model(root, region, previous, extension, work):
    raw = pin(HERE/"inline.hepta.inc", RAW)
    generated = subprocess.check_output([sys.executable, "-IB", HERE/"inline_calls.py",
                                         root, previous], timeout=30)
    need(raw == generated, "authoring")
    _, reference, _ = layout4.setup(root, region)
    for name, data, wanted in [("inline", raw, EXE), ("simple", pin(extension/"v1v2.hepta.inc", SIMPLE), BEFORE)]:
        actual = arm(region/"g3", data)
        need(actual == reference(data)[0] and digest(actual) == wanted, "frontend image")
        save(work/name, actual)


if __name__ == "__main__":
    model(*(Path(s).resolve(strict=True) for s in sys.argv[1:]))
