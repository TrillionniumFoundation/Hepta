# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Replay the prespecified comparisons on the supplemental layout rows."""
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import analyze
from placement import schedule, MODES, PADS, BLOCKS
from collect import check, digest


def main(path):
    rows = [json.loads(s) for s in path.read_bytes().splitlines()]
    check(len(rows) == 4*BLOCKS, "samples")
    for row, design in zip(rows, schedule()):
        check({key: row[key] for key in design} == design, "design")
        for key in MODES:
            check(set(row["ns"][key]) == set(PADS) and min(row["ns"][key].values()) > 0, "all labels")
    analyze.BLOCKS = BLOCKS
    data = {}
    for mode in MODES:
        rust = "rust_hot" if mode == "hot" else "rust"
        values = {k: round(median(row["ns"][mode][k] for row in rows)/analyze.COUNT, 5) for k in PADS}
        groups = [[row["ns"][mode] for row in rows if row["block"] == i] for i in range(BLOCKS)]
        result = analyze.ratios(groups, [("fused", "cpp"), ("fused", rust), ("rust_hot", "rust")])
        data[mode] = dict(median_ns=values, paired_ratio=result)
    print(json.dumps(dict(raw=digest(path.read_bytes()), paired=len(rows), results=data), sort_keys=True, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
