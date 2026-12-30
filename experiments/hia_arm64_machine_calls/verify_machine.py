# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Offline control and component packaging, using the fixed direct target CLI."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import json

HERE = Path(__file__).resolve().parent
LINK = "7554d06be1fa4d0d30c0ad2ed2ad58ddf4915963478af4dc52c4c1e88b4bdead"
BASES = {
    "hia_arm64_entry_calls":"b7652d7dbb928812e95246e2250aa0f18f1ab1c924a2a6f9016a6a5978e6ee46",
    "hia_arm64_entry_batch":"fb72a67e7954ca2857e2b8b480b412ddf62b4c8b6b6a08d50d54a3284ddd8e5b",
    "hia_arm64_link_calls":"a3e48d7711456ef2633bb733ea3ad0b9da54181cf70c4a3331d09c035a2e79be",
}


def prior(c,e):
    # The two compact receipts index per-run digests, not ELF digests.
    # Rejoin the path IDs with the same Linux target rows. Runtime prefixes
    # at 237 and 241 have no independent objects in the target table.
    table = e/"hia_arm64_runtime_targets"
    ids = {"h":range(570),"r":[i for i in range(796) if i not in (237,241)]}
    pins = {"h":("hepta.jsonl","e002d4b9803731a735f962b4e4e77e247708eddf9c9c24bb056de64c0319c85e"),
            "r":("runtime.jsonl","9f6032ea5a4a2f01d22feaae050e218c36cb0d1418fcf1add5b9e622300daa1a")}
    mapping = {}
    for kind,(file,sha) in pins.items():
        rows = map(json.loads,c.pin(table/file,sha).splitlines())
        for i,row in zip(ids[kind],rows,strict=True):
            mapping[kind+str(i)] = row["objects"][0]
    paths = {}
    for name,key in BASES.items():
        doc = json.loads(c.pin(e/name/"results.json",key))
        items = {k:mapping[k] for k in doc.get("digests",{})}
        if not items:
            items = {"h"+i:r["objects"][0] for i,r in doc["records"].items()}
        for path,digest in items.items():
            c.need(digest == mapping[path] and (path not in paths or paths[path] == digest),"earlier object")
            paths[path] = digest
    c.need(len(paths) == 390 and len(set(paths.values())) == 348,"earlier totals")
    return paths


def run(root,kit,tmp):
    e = root/"experiments"
    sys.path[:0] = [str(HERE),str(e/"hia_arm64_link_calls"),str(e/"hia_arm64_cold_start")]
    import verify as c
    previous = prior(c,e)
    c.pin(e/"hia_arm64_link_calls/native.py",LINK)
    import native
    import build_cases
    import machine_cases
    ids = {*build_cases.IDS,*machine_cases.IDS}
    c.need(len(ids) == 25 and all("h"+str(i) not in previous for i in ids),"additional paths")
    t = native.Native(root,kit,tmp,ids)
    products = build_cases.Build(t,native).run()
    controls = machine_cases.run(t)
    c.need(t.records.keys() == ids,"coverage")
    fresh = {r["objects"][0] for r in t.records.values()}
    old = set(previous.values())
    c.need(t.records[355]["objects"][0] == products["object"],"same encoding object")
    steps = [step for r in t.records.values() for step in r["runs"]]
    transitions = [t.records[i]["control"] for i in machine_cases.IDS]
    calls = sum(x["calls"] for x in transitions)
    summary = dict(paths=len(ids),objects=len(fresh),additional=len(fresh-old),targets=len(ids)*len(native.TARGETS),
                   build_steps=len(steps),control_steps=calls,calls=len(steps)+calls,
                   nonempty=sum(bool(r["input_bytes"]) for r in steps)+sum(r["nonempty"] for r in transitions),
                   bytes=sum(r["frame_bytes"] for r in steps)+sum(r["bytes"] for r in transitions),
                   vm_steps=sum(r["steps"] for r in steps+transitions),combined_paths=len(previous)+len(ids),
                   combined_objects=len(old|fresh))
    return dict(targets=native.TARGETS,assembler=native.DIRECT,build_pair=products,controls=controls,
                summary=summary,records=t.records)


if __name__ == "__main__":
    source,kit = (Path(p).resolve(strict=True) for p in sys.argv[1:])
    with TemporaryDirectory() as folder:
        result = run(source,kit,Path(folder))
    print(json.dumps(result,sort_keys=True,indent=2))
