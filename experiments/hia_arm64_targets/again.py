# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Rebuild and read back each target in reverse order. Do not execute objects."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from readback import catalog, describe
from verify import TARGETS, IMAGE, checked, need


def main(root, windows, exe):
    checked(exe, IMAGE)
    pinned = checked(windows/"cases.jsonl", "ccc5382a13e52f7830b61e727f3f48d69278e44741750025e3eff627485f42b3")
    refs = {r["path"]: r for r in map(json.loads, pinned.splitlines())}
    host = {"aarch64": [], "x86_64": ["qemu-aarch64"]}[platform.machine()]
    cases = catalog()
    need(set(cases) == set(refs), "case keys")

    def one(row):
        path = row["path"]
        src = checked(root/path, row["source"])
        reference = refs[path]
        need(reference["source"] == row["source"], "source")
        reports = []
        for target in reversed(TARGETS):
            data = subprocess.check_output(host+[exe], input=target.encode()+b"\n"+src, timeout=65)
            meta = describe(target, row, data)
            need(meta["exports"] == reference["exports"], (path, "exports"))
            reports.append(meta)
            try:
                describe(target, row, data[:-1])
            except ValueError:
                continue
            raise ValueError("truncated object accepted")
        need(len({m["functions"] for m in reports}) == 1, "function count")
        need(len({m["text_sha256"] for m in reports[1:4]}) == 1, "common mobile body")
        return reports

    totals = Counter()
    log = sha256()
    with ThreadPoolExecutor(max_workers=4) as pool:
        for reports in pool.map(one, reversed(list(cases.values()))):
            totals.update(programs=1, objects=5, truncated_rejected=5, functions_per_target=reports[0]["functions"],
                          exports_per_target=len(reports[0]["exports"]), public_programs=int(bool(reports[0]["exports"])))
            for row in reports:
                log.update(json.dumps(row, sort_keys=True, separators=(",", ":")).encode()+b"\n")
    print(json.dumps(dict(counts=totals, readback_sha256=log.hexdigest(), corpus_executions=0),
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
