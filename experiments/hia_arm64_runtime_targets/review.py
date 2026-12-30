# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Verify the five object formats, link all of them and read back the linked instruction bytes."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import re
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from emit import TARGETS, check, need, digest, catalog


def setup(prior, win, mach, typed):
    check(prior/"verify.py", "048a872769290cb3d79c85f040eebc0674fa56965dea1864ad8e9de6f2d2c3c8")
    check(win/"model_win.py", "6d7a4486e0b2f86b2cc12e19b3c3593014445c068dad2413d85f7702c1f08ce0")
    check(mach/"model.py", "3e209af54113df216bf70ed128d25ec6e92dece37b38a0a400bb39228e87fea0")
    check(typed/"a64.py", "5476f84a37897c28b2cfb468bfb0fbae0a88caab5184058563c30652ba4e9bee")
    sys.path[:0] = [str(prior), str(win), str(mach), str(typed)]
    import model_runtime
    import link_check
    import readback
    need(TARGETS == readback.TARGETS, "fixed target order")


def one(args):
    import model_runtime
    import link_check
    import readback
    i, base, record, cache, out = args
    try:
        src = check(base/record["path"], record["source"])
        raw, payload = zlib.decompress((cache/str(i)).read_bytes()).split(b"\n", 1)
        row = json.loads(raw)
        need(row["path"] == record["path"] and row["source"] == record["source"], "input")
        if i < 796:
            need(row["objects"][0] == record["object"] and row["sizes"][0] == record["bytes"], "Linux")
        else:
            need(row == record, "Hepta compatibility")
        objects, exports = [], []
        for k, t in enumerate(TARGETS):
            n = row["sizes"][k]
            obj, payload = payload[:n], payload[n:]
            info = readback.describe(t, row, obj)
            objects.append(obj)
            exports.append(info["exports"])
        need(not payload and all(r == exports[0] for r in exports), "consistent export set")
        widths = {}
        if i in (11, 12):
            for name, params in re.findall(rb"^fn ([^(]+)\((.*?)\) -> \(u32\)", src, re.M):
                types = [a.split(b":")[1] for a in params.split(b",")]
                arity = model_runtime.WIDE[name.decode()]
                need(types == [b"u32"]*arity, "wide u32 source")
                widths[name.decode()] = arity
            need(len(widths) == (2 if i == 11 else 1), "wide signature set")
        sections, spans, facts = model_runtime.verify(objects, widths)
        if i < 796:
            need(facts["symbols"] == record["functions"], "symbol count")
        links, counters = link_check.link(objects, sections, spans, out)
        facts.update(counters)
        facts.update(links=5)
        res = dict(**row, links=links, exports=exports[0], symbols=facts["symbols"])
        return res, facts
    except Exception as err:
        raise ValueError((i, record["path"], str(err))) from err


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))+"\n"


def main(h, runtime, extra, prior, ledger, win, mach, typed, cache, out):
    records, tree = catalog(prior, ledger)
    out.mkdir(mode=0o700)
    items = [(i, runtime if i < 791 else extra if i < 796 else h, r, cache, out)
             for i, r in enumerate(records+tree) if i not in (237, 241)]
    groups = {"runtime": [], "hepta": []}
    totals = {key: Counter() for key in groups}
    with ProcessPoolExecutor(2, initializer=setup, initargs=(prior, win, mach, typed)) as pool:
        for idx, (row, stats) in enumerate(pool.map(one, items)):
            key = "runtime" if idx < 794 else "hepta"
            groups[key].append(row)
            totals[key].update(stats)
            if idx % 100 == 0:
                print(idx, flush=True)
    result = dict(targets=TARGETS, counts=totals, ledgers={}, executed_corpus=0,
                  prefixes=[237, 241], rejected_prefix_requests=10)
    for key, rows in groups.items():
        raw = "".join(map(canonical, rows)).encode()
        (out/(key+".jsonl")).write_bytes(raw)
        result["ledgers"][key] = dict(sha256=digest(raw),
                                      bytes=[sum(r["sizes"][k] for r in rows) for k in range(5)])
    (out/"results.json").write_text(json.dumps(result, sort_keys=True, indent=2)+"\n")


if __name__ == "__main__":
    main(*(Path(s).resolve() for s in sys.argv[1:]))
