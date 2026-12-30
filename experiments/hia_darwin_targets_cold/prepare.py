# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Prepare a source-only cold-build kit from an audited source tree."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from bootstrap import checked, need, digest, SEED, STREAM


def prepare(root, output):
    previous = root/"experiments/hia_arm64_platform_boot"
    old = root/"experiments/hia_arm64_cold_start"
    checked(previous/"start.py", "2d0c0c5f5e0ec3146ecf9776edb8fc3e73f8cf3c9c27360056bf2426a7bb6a8a")
    checked(old/"source.py", "b3c97028d13ac7fbe1c24a34735341468a8052ccd3d46dbebdee59bf7e85ca91")
    seed = checked(old/"seed.py", SEED)
    sys.path.insert(0, str(previous))
    import start
    units = start.pieces(root)
    import source
    patch = checked(HERE/"writer.patch", "bb78d58c7019bb828c3993feffc3b1bea6858f5019c163c5f8bde349e785d2b9")
    units[8] = source.apply(units[8], patch)
    stream = b"".join(units)
    need(digest(stream) == STREAM and len(units) == 11, "Darwin source stream")
    output.mkdir(mode=0o700)
    for name in ("build.sh", "bootstrap.py"):
        (output/name).write_bytes((HERE/name).read_bytes())
    (output/"seed.py").write_bytes(seed)
    (output/"stream").write_bytes(stream)


if __name__ == "__main__":
    prepare(Path(sys.argv[1]).resolve(strict=True), Path(sys.argv[2]))
