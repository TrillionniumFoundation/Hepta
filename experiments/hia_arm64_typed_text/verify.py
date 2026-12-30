# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Rebuild the two HIA tools, check all typed objects, and account for the input set."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import a64
from a64 import need

TOOLS = {
    "frontend": ("9597f36505d8bf54fd6d6ee72445d00068ccfa85a297da30b74fa5e632ef1867",
                 "614f4f0445133f46c86d4e92e3606384c5200b876a91e0f939598eda0c32b542"),
    "emit": ("e93cb6809b5dd1d753b2f2fa49a9d84bd7fa433556852d3cd10b83004b621866",
             "a658328fb42750b25208f1df05a20246c9fc871fd4b1f368af44dc56b0a85137"),
}


def build(root, region, owned, folder, targets, work, tools):
    result = {}
    _, model, cli = tools.layout4.setup(root, region)
    tools.pin(folder/"builder", tools.IMAGE)
    for name, path in [("frontend", targets/"frontend.hepta"), ("emit", HERE/"emit.hepta.inc")]:
        source, image = TOOLS[name]
        data = tools.pin(path, source)
        if name == "emit":
            regenerated = subprocess.check_output([sys.executable, "-IB", HERE/"generate.py", root, owned],
                                                  timeout=50)
            need(data == regenerated, "source")
        actual = tools.arm(folder/"builder", data)
        _, text = model(data)
        need(tools.layout4.image4(cli, text) == actual and tools.digest(actual) == image, name)
        tools.save(work/name, actual)
        result[name] = dict(source=source, executable=image, text=tools.digest(text))
    return result


def count_nodes(v):
    if type(v) is dict:
        return 1 + sum(map(count_nodes, v.values()))
    return 1 + (sum(map(count_nodes, v)) if type(v) is list else 0)


def layout(doc, core):
    n = count_nodes(doc)
    slots = 2
    while slots < n*3:
        slots *= 2
    state_end = 128 + slots*24 + 4096*40 + n*120
    need(0 < n <= 18000 and state_end <= 4194304, "arena")
    need(len(core) <= 262144 and 64+56*n+len(core) <= 1500000, "decoded")
    return dict(nodes=n, slots=slots, state_end=state_end)


def run(root, owned, previous, matrix, region, folder, targets, work):
    sys.path[:0] = [str(previous), str(root)]
    import check_json
    import compile_filters as tools
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    arm, digest = tools.arm, tools.digest
    inputs = check_json.read_files(root, matrix, folder)
    prior = json.loads(tools.pin(owned/"results.json", "dac08e64d876f99c9e22bd01b6ca144598c5d4e141e66615c37d56bb526d8570"))
    builds = build(root, region, owned, folder, targets, work, tools)
    cases = {}
    residual = [json.loads(line) for line in tools.pin(matrix, check_json.MATRIX).splitlines()]
    view = [json.loads(line) for line in tools.pin(region/"result.jsonl", tools.layout4.PINS["result.jsonl"]).splitlines()]
    tree = [row for row in view if row["group"] == "tree"]
    old = {row["path"]: row["source"] for row in tree if row["new"] == 0}
    pending = {row["path"]: row["source"] for row in tree if row["new"] == 75}
    need(len(tree) == 570 and len(old) == 457 and not (old.keys() & pending.keys()), "split")
    need(pending == {row["path"]: row["source"] for row in residual}, "same residual")
    need({p.relative_to(root).as_posix() for p in root.rglob("*.hepta")} == old.keys() | pending.keys(),
         "the 570-path snapshot is required")
    for path, stamp in old.items():
        tools.pin(root/path, stamp)
    for i, row in enumerate(residual):
        path = row["path"]
        raw = tools.pin(root/path, row["source"])
        if path in inputs:
            route = check_json.mode(json.loads(raw))
            if route in {"private", "exports"}:
                core = raw
            else:
                check_json.compare_one(folder, raw, work/f"case{i}")
                core = (work/f"case{i}"/"core").read_bytes()
            reference = verify_program(json.loads(raw))
        else:
            route = "cross" if row["accepted"] else "new"
            core = arm(work/"frontend", raw)
            reference = assemble_program(raw)
        doc = reference.as_dict()
        need(doc == json.loads(core), ("Core", path))
        obj = arm(work/"emit", core)
        code, labels, symbols = a64.statements(doc)
        text = a64.clang_text(code, labels)
        need(a64.expected(text, symbols) == obj and obj[64:64+len(text)] == text, ("object", path))
        if path in inputs:
            need(prior["cases"][path]["object"] == digest(obj), ("preserve", path))
        cases[path] = dict(route=route, raw=digest(raw), core=digest(core), text=digest(text), object=digest(obj),
                           **layout(doc, core), instructions=len(code), bytes=len(obj), functions=len(symbols),
                           global_symbols=sum(g for _, g, _, _ in symbols),
                           late_entries=sum(f["blocks"][0]["id"] != f["entry"] for f in doc["functions"]))
    counts = Counter(row["route"] for row in cases.values())
    need(counts["new"] == 28 and counts["cross"] == 29 and len(cases) == 113, "routes")
    totals = {key: sum(rec[key] for rec in cases.values()) for key in
              ("bytes", "functions", "global_symbols", "late_entries", "instructions")}
    return dict(tools=builds, routes=counts, earlier_elf=len(old), totals=totals, cases=cases,
                combined=digest("".join(r["object"] for r in cases.values()).encode()))


if __name__ == "__main__":
    paths = [Path(s).resolve(strict=True) for s in sys.argv[1:]]
    with TemporaryDirectory() as temp:
        print(json.dumps(run(*paths, Path(temp)), sort_keys=True, indent=2))
