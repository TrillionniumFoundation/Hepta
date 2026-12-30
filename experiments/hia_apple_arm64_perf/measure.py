# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Balanced paired timing for the six pinned binaries only."""
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import platform
import random
import subprocess
import sys

HERE = Path(__file__).resolve().parent
NAMES = ("multi", "inline", "plan", "fused", "rust", "cpp")
MODES = ("direct", "indirect", "hot")
SEEDS = {"first": 1729559, "holdout": 7236673}
BLOCKS = 10
COUNT = 1 << 20


def schedule():
    for label, seed in SEEDS.items():
        gen = random.Random(seed)
        for block in range(BLOCKS):
            labels = list(NAMES)
            gen.shuffle(labels)
            # Williams square. Each label occurs once per position and follows
            # each other label once inside the six complete rows of this block.
            orders = [[labels[(j+i) % 6] for i in (0,1,5,2,4,3)] for j in range(6)]
            gen.shuffle(orders)
            modes = list(permutations("012"))
            gen.shuffle(modes)
            for order, mode in zip(orders, modes):
                yield dict(split=label, block=block, order=order, modes="".join(mode), seed=gen.getrandbits(32))


def main(folder, path):
    if platform.system() != "Darwin" or platform.machine() != "arm64":
        raise ValueError("Apple Silicon")
    pinned = json.loads((HERE/"inventory.json").read_bytes())
    for label in NAMES:
        exe = folder/label
        if exe.is_symlink() or sha256(exe.read_bytes()).hexdigest() != pinned["objects"][label]["image"]:
            raise ValueError(label)
    with path.open("x") as out:
        for row in schedule():
            timings = {name: {} for name in MODES}
            outcomes = set()
            for name in row["order"]:
                args = [folder/name, str(row["seed"]), row["modes"]]
                results = subprocess.check_output(args, timeout=6).decode().splitlines()
                if len(results) != len(MODES):
                    raise ValueError("mode count")
                for expected, line in zip(row["modes"], results):
                    mode, elapsed, answer = map(int, line.split())
                    if str(mode) != expected or elapsed <= 0:
                        raise ValueError("schedule")
                    timings[MODES[mode]][name] = elapsed
                    outcomes.add(answer)
            if len(outcomes) != 1:
                raise ValueError("cross-check")
            row.update(ns=timings, result=outcomes.pop())
            print(json.dumps(row, sort_keys=True, separators=(",", ":")), file=out, flush=True)
    print(sha256(path.read_bytes()).hexdigest())


if __name__ == "__main__":
    main(*(Path(p).resolve() for p in sys.argv[1:]))
