# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Read back each cached object against a fixed ledger, then reject its one-byte truncation."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from lookup import TARGETS, need, rows, describe
from emit import catalog


def main(cache, prior, manifest):
    sys.path.insert(0, str(prior))
    runtime, tree = catalog(prior, manifest)
    ledgers = {group: rows(group) for group in ("runtime", "hepta")}
    totals, order = Counter(), sha256()
    for i, record in enumerate(runtime+tree):
        if i in (237, 241):
            need(not (cache/str(i)).exists(), "orphan fragment")
            continue
        group = "runtime" if i < len(runtime) else "hepta"
        row = ledgers[group][record["path"]]
        need(row["source"] == record["source"], "source binding")
        raw = zlib.decompress((cache/str(i)).read_bytes()).split(b"\n", 1)[1]
        for t, n in zip(TARGETS, row["sizes"], strict=True):
            obj, raw = raw[:n], raw[n:]
            report = describe(group, t, row, obj)
            order.update((json.dumps(report, sort_keys=True, separators=(",", ":"))+"\n").encode())
            totals.update(objects=1)
            try:
                describe(group, t, row, obj[:-1])
            except ValueError:
                totals.update(truncated_rejected=1)
            else:
                raise ValueError("truncated object accepted")
        need(not raw, "trailing bytes")
    for join in json.loads((HERE/"joins.json").read_text()):
        row = ledgers["runtime"][runtime[join["whole"]]["path"]]
        need(join["objects"] == row["objects"] and join["source"] == row["source"], "joined object")
        totals.update(joined=1)
    distinct = {}
    all_sources = set()
    for group, table in ledgers.items():
        sources = {r["source"] for r in table.values()}
        all_sources.update(sources)
        distinct[group] = len(sources)
    print(json.dumps(dict(reports=order.hexdigest(), counts=totals, distinct=distinct,
                          combined_sources=len(all_sources)), sort_keys=True, indent=2))


if __name__ == "__main__":
    main(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
