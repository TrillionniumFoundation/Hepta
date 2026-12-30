# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Diagnostic harness for the fixed grammar controller and five stages."""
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
    rx = e/"hia_arm64_regex_calls"
    sys.path.insert(0,str(rx))
    c.pin(rx/"controlled.py","35d84560e19eed0a16b82dfe271361b6b975e1cd649bdf5a1c9b6a7ba88b0cfc")
    c.pin(rx/"regex_cases.py","ad05adcd3fe4cf2ebfbf3c57c9b928912c4be15802278bd276f1911226353001")
    history = json.loads(c.pin(rx/"results.json","6ec86f7d2a23a627f8fda2b8913fdc4a702b7a7a19ed58d3860c849c8043feb6"))
    import pipeline
    earlier = old.prior(c,e)
    controls = json.loads(c.pin(mach/"results.json",HISTORY))
    earlier.update({"h"+i:row["objects"][0] for i,row in controls["records"].items()})
    language = json.loads(c.pin(e/"hia_arm64_language_calls/results.json",LANGUAGE))
    earlier.update({"r"+i:row["object"] for i,row in language["records"].items()})
    c.need(len(earlier) == 440 and len(set(earlier.values())) == 391,"earlier records")
    rows = map(json.loads,c.pin(e/"hia_arm64_runtime_targets/runtime.jsonl",INDEX).splitlines())
    lookup = {i:r for i,r in zip((i for i in range(796) if i not in (237,241)),rows,strict=True)}
    earlier.update({"r"+i:row["objects"][0] for i,row in history["records"].items()})
    c.need("r491" not in earlier and len(earlier) == 446 and len(set(earlier.values())) == 397,"prior calls")
    ids = (491,492,494,495,497,500)
    tools = {}
    for i in ids:
        scratch = tmp/str(i)
        scratch.mkdir()
        tools[i] = t = native.Native(root,kit,scratch,())
        t.root = runtime
        t.approved = {i:lookup[i]}
    products = {row["pattern"]:row["products"] for row in history["cases"]["streams"]}
    cases = pipeline.run(tools,products)
    records = {i:tools[i].records[i] for i in ids}
    runs = [r for item in records.values() for r in item["runs"]]
    local = records[491]["runs"]
    earlier["r491"] = records[491]["objects"][0]
    stats = dict(paths=len(ids),new_paths=1,objects=len({row["objects"][0] for row in records.values()}),
                 targets=len(ids)*len(native.TARGETS),calls=len(runs),large_frames=len(local),
                 controller_bytes=sum(x["size"] for x in local),bytes=sum(x["size"] for x in runs),
                 controller_steps=sum(x["steps"] for x in local),steps=sum(x["steps"] for x in runs),
                 extended=sum(x.get("exhausted",False) for x in runs),
                 combined_objects=len(set(earlier.values())),combined_paths=len(earlier))
    return dict(targets=native.TARGETS,assembler=native.DIRECT,records=records,cases=cases,summary=stats)


if __name__ == "__main__":
    root,rt,kit = (Path(p).resolve(strict=True) for p in sys.argv[1:])
    with TemporaryDirectory() as wd:
        result = snapshot(root,rt,kit,Path(wd))
    print(json.dumps(result,sort_keys=True,indent=2,ensure_ascii=False))
