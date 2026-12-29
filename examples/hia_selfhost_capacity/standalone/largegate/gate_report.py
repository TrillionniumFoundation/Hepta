# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Decode a HIAQv001 measurement. This adapter does not admit or execute Core."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from
import sys

FIELDS = ("magic stage code public study source_bytes line_budget_items line_bytes_max functions blocks operations "
          "wire_bytes nodes max_blocks_per_function core_functions core_blocks core_operations cells_bytes "
          "tree_bytes heap_request payload_bytes workspace_bytes assembly schema_byte").split()
BUDGET_FIELDS = ("source_bytes line_budget_items functions blocks operations nodes line_bytes_max wire_bytes "
                 "max_blocks_per_function").split()
PUBLIC = (1048576, 16384, 256, 4096, 16384, 262144, 16384, 8388608, 4096)
STUDY = (4194304, 98304, 1024, 12288, 61440, 1048576, 16384, 8388608, 4096)
STAGES = ["qualified", "reader_refused", "allocation_failed", "core_refused", "counts_disagree",
          "study_limits_exceeded", "output_too_small"]


def need(ok, message):
    if not ok:
        raise ValueError(message)


def flags(row, limits):
    return sum(1 << bit for bit, (key, limit) in enumerate(zip(BUDGET_FIELDS, limits, strict=True))
               if row[key] > limit)


def layout(n, projected):
    def table(size):
        return 1 << (max(2, size) - 1).bit_length()
    nodes = min(projected, 1048576)
    temporary = 8 * table(2 * min(1 + n // 4, 1048576))
    cells = max(temporary, 128 + 4096 * 40 + 24 * table(4 * nodes) + 120 * nodes)
    tree = max(128 + 65 * 32, 64 + 56 * nodes + n)
    return cells, tree


def split(raw):
    need(len(raw) >= 192 and raw[:8] == b"HIAQv001", "missing report")
    row = dict(zip(FIELDS, unpack_from("<24Q", raw), strict=True))
    row.pop("magic")
    need(len(raw) == 192+row["payload_bytes"], "payload framing")
    need(row["stage"] < len(STAGES), "unknown stage")
    if row["stage"] in (0, 5, 6):
        need(row["public"] == flags(row, PUBLIC) and row["study"] == flags(row, STUDY), "budget discrepancy")
        need(all(row[k] == row["core_"+k] for k in ("functions", "blocks", "operations")), "inventory discrepancy")
        need((row["cells_bytes"], row["tree_bytes"]) == layout(row["wire_bytes"], row["nodes"]),
             "layout discrepancy")
        need(row["heap_request"] == row["wire_bytes"] + row["cells_bytes"] + row["tree_bytes"],
             "allocation discrepancy")
        if row["stage"] == 5:
            need(row["code"] == row["study"] != 0, "expected study limit detail")
        if row["stage"] == 6:
            need(row["code"] == 4294967294 and row["study"] == 0, "expected framing limit detail")
    if row["stage"] == 0:
        need(row["code"] == row["study"] == 0 and 0 < row["payload_bytes"] == row["wire_bytes"],
             "inconsistent success")
    else:
        need(row["payload_bytes"] == 0, "unexpected payload on refusal")
    return row, raw[192:]


def report(raw):
    row, wire = split(raw)
    complete = row["stage"] in (0, 5, 6)
    def over(key):
        return [k for i, k in enumerate(BUDGET_FIELDS) if row[key] & (1 << i)] if complete else None
    return dict(schema="hepta.qualifier.report.v1", stage=STAGES[row["stage"]], counters=row,
                public_exceeded=over("public"), study_exceeded=over("study"),
                ordered_core_sha256=sha256(wire).hexdigest() if wire else None), wire


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wire", type=Path, help="write the reader JSON to a new file on success")
    parser.add_argument("--public-limits", action="store_true", help="also require that no public budget is exceeded")
    args = parser.parse_args()
    evidence, wire = report(sys.stdin.buffer.read())
    release = bool(wire) and (not args.public_limits or not evidence["public_exceeded"])
    if args.wire and release:
        with args.wire.open("xb") as stream:
            stream.write(wire)
    print(json.dumps(evidence, indent=2, sort_keys=True))
    raise SystemExit(0 if release else 1)
