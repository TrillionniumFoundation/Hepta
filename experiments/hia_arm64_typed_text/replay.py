# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Generate the original restricted ELF images and reproduce the fixed partition."""
import json
from pathlib import Path
import sys


def verify(root, region, previous):
    sys.path.insert(0, str(previous))
    from compile_filters import arm, digest, pin, need, layout4
    pin(region/"g3", layout4.PINS["g3"])
    raw = pin(region/"result.jsonl", layout4.PINS["result.jsonl"])
    images = {}
    rejected = {}
    for line in raw.splitlines():
        row = json.loads(line)
        if row["group"] != "tree":
            continue
        p = row["path"]
        data = pin(root/p, row["source"])
        result = arm(region/"g3", data, row["new"])
        if row["new"] == 75:
            rejected[p] = digest(data)
            continue
        need(row["new"] == 0 and len(result) == row["image_bytes"] and digest(result) == row["image"], p)
        images[p] = digest(result)
    need(len(images) == 457 and len(rejected) == 113 and not images.keys() & rejected.keys(), "partition")
    return dict(elf=len(images), original_rejections=len(rejected),
                images=digest(json.dumps(images, sort_keys=True).encode()),
                complement=digest(json.dumps(rejected, sort_keys=True).encode()))


if __name__ == "__main__":
    print(json.dumps(verify(*(Path(s).resolve(strict=True) for s in sys.argv[1:])), sort_keys=True))
