# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Report every elapsed time and paired block-resampled intervals without filtering."""
from hashlib import sha256
import json
import math
from pathlib import Path
import random
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from measure import NAMES, MODES, BLOCKS, COUNT, SEEDS, schedule


def ratios(groups, pairs):
    values = []
    for a, b in pairs:
        x = [[math.log(row[a]/row[b]) for row in rows] for rows in groups]
        flat = [z for group in x for z in group]
        rng = random.Random(92008)
        reps = sorted(math.exp(median(v for group in rng.choices(x, k=BLOCKS)
                                      for v in group)) for _ in range(5000))
        values.append((a+"/"+b, dict(median=round(math.exp(median(flat)), 5),
                                     ci95=[round(reps[i], 5) for i in (124,4874)],
                                     faster=sum(v < 0 for v in flat))))
    return dict(values)


def main(filename):
    samples = [json.loads(line) for line in filename.read_text().splitlines()]
    design = list(schedule())
    if len(samples) != len(design):
        raise ValueError("incomplete trial")
    for row, expected in zip(samples, design):
        if expected != {k: row[k] for k in expected} or row["ns"].keys() != set(MODES):
            raise ValueError("order")
        for values in row["ns"].values():
            if set(values) != set(NAMES) or any(type(t) is not int or t <= 0 for t in values.values()):
                raise ValueError("timings")
    pairs = [("inline","multi"), ("plan","inline"), ("fused","multi"),
             ("fused","plan"), ("fused","cpp"), ("fused","rust"), ("rust","cpp")]
    result = {}
    for split in SEEDS:
        result[split] = {}
        for key in MODES:
            groups = [[r["ns"][key] for r in samples if r["split"] == split and r["block"] == i]
                      for i in range(BLOCKS)]
            times = {}
            for label in NAMES:
                vals = sorted(r[label]/COUNT for block in groups for r in block)
                times[label] = [round(f(vals), 5) for f in (median, min, max)]
            result[split][key] = dict(ns_median_min_max=times, paired_ratio=ratios(groups, pairs))
    print(json.dumps(dict(raw=sha256(filename.read_bytes()).hexdigest(), sequences=len(samples),
                          updates=COUNT, results=result), indent=2, sort_keys=True))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
