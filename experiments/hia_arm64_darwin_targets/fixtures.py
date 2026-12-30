# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Recreate the fixed, human-readable wide u32 test sources."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from assemble import checked


def main(older):
    checked(older/"synthetic.py", "6d0c8ec5091e87b45ad36e2aaada65fb1e706f9feb213e05fc0555f5ee7d67e7")
    sys.path.insert(0, str(older))
    from synthetic import program
    print(json.dumps({n: program(n).decode() for n in (9, 18, 108, 128)}, separators=(",", ":")))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(strict=True))
