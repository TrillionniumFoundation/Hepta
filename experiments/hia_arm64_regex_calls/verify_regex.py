# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Diagnostic harness for six fixed grammar-table computation entries."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys

HERE = Path(__file__).resolve().parent
INDEX = "9f6032ea5a4a2f01d22feaae050e218c36cb0d1418fcf1add5b9e622300daa1a"
MACHINE = "f8b1d9b083e8a794411c29ed1dadc4012940354911149616b448578439f89d18"
HISTORY = "1f46c0285daeebaa07bb0222b3e2d0ce764006698eb92c7049ba69ad71cc07f8"
LANGUAGE = "a8f833625eb1f671fb660bc602a9d3cfeca82dcb920725adf690194cec0d48d7"


def snapshot(root,runtime,kit,tmp):
    e = root/"experiments"
    mach = e/"hia_arm64_machine_calls"
    sys.path[:0] = [str(HERE),str(mach),str(e/"hia_arm64_link_calls"),str(e/"hia_arm64_cold_start")]
    import verify as c
    c.pin(mach/"verify_machine.py",MACHINE)
    import verify_machine as old
    c.pin(e/"hia_arm64_link_calls/native.py",old.LINK)
    import native
    import regex_cases
    earlier = old.prior(c,e)
    controls = json.loads(c.pin(mach/"results.json",HISTORY))
    earlier.update({"h"+i:row["objects"][0] for i,row in controls["records"].items()})
    language = json.loads(c.pin(e/"hia_arm64_language_calls/results.json",LANGUAGE))
    earlier.update({"r"+i:row["object"] for i,row in language["records"].items()})
    c.need(len(earlier) == 440 and len(set(earlier.values())) == 391,"earlier records")
    rows = map(json.loads,c.pin(e/"hia_arm64_runtime_targets/runtime.jsonl",INDEX).splitlines())
    lookup = {i:r for i,r in zip((i for i in range(796) if i not in (237,241)),rows,strict=True)}
    ids = {492,494,495,497,499,500}
    c.need(len(ids) == 6 and all("r"+str(i) not in earlier for i in ids),"new paths")
    t = native.Native(root,kit,tmp,())
    t.root = runtime
    t.approved = {i:lookup[i] for i in ids}
    result = regex_cases.exercise(t,lookup[491])
    c.need(t.records.keys() == ids,"all paths")
    runs = [r for item in t.records.values() for r in item["runs"]]
    objects = {row["objects"][0] for row in t.records.values()}
    refused = sum(bool(r["denied"]) for r in runs)
    table_requests = sum(r["status"] == 0xffffffe0 for r in runs)
    c.need(table_requests == 4 and len(objects) == 6,"stage totals")
    stats = dict(paths=len(ids),objects=len(objects),targets=len(ids)*len(native.TARGETS),calls=len(runs),
                 bytes=sum(x["size"] for x in runs),steps=sum(x["steps"] for x in runs),
                 extended=sum(x["exhausted"] for x in runs),refused=refused,table_requests=table_requests,
                 combined_objects=len(set(earlier.values())|objects),combined_paths=len(earlier)+len(ids))
    return dict(targets=native.TARGETS,assembler=native.DIRECT,cases=result,summary=stats,records=t.records)


if __name__ == "__main__":
    root,rt,kit = (Path(p).resolve(strict=True) for p in sys.argv[1:])
    with TemporaryDirectory() as wd:
        result = snapshot(root,rt,kit,Path(wd))
    print(json.dumps(result,sort_keys=True,indent=2,ensure_ascii=False))
