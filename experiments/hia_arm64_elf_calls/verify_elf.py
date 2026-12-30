# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Diagnostic harness for the CLI, scalar stages and two linkers."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys

HERE = Path(__file__).resolve().parent
MACHINE = "f8b1d9b083e8a794411c29ed1dadc4012940354911149616b448578439f89d18"
HISTORY = "1f46c0285daeebaa07bb0222b3e2d0ce764006698eb92c7049ba69ad71cc07f8"
LANGUAGE = "a8f833625eb1f671fb660bc602a9d3cfeca82dcb920725adf690194cec0d48d7"


def snapshot(root,kit,tmp):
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
    history = json.loads(c.pin(rx/"results.json","6ec86f7d2a23a627f8fda2b8913fdc4a702b7a7a19ed58d3860c849c8043feb6"))
    import arithmetic
    earlier = old.prior(c,e)
    controls = json.loads(c.pin(mach/"results.json",HISTORY))
    earlier.update({"h"+i:row["objects"][0] for i,row in controls["records"].items()})
    language = json.loads(c.pin(e/"hia_arm64_language_calls/results.json",LANGUAGE))
    earlier.update({"r"+i:row["object"] for i,row in language["records"].items()})
    c.need(len(earlier) == 440 and len(set(earlier.values())) == 391,"earlier records")
    earlier.update({"r"+i:row["objects"][0] for i,row in history["records"].items()})
    c.need("r491" not in earlier and len(earlier) == 446 and len(set(earlier.values())) == 397,"prior calls")
    control = json.loads(c.pin(e/"hia_arm64_regex_controller/results.json",
                               "2dbd840acfe1f64d854a712251637ccadc6ea6d60a87f35a5e1dff70a0c1a113"))
    earlier["r491"] = control["records"]["491"]["objects"][0]
    prior = json.loads(c.pin(e/"hia_arm64_coff_calls/results.json",
                             "2119be2f5a739fcd9516722a24983ba91152e1918ea1c90ef84f29e58db890b8"))
    earlier.update({"h"+i:row["objects"][0] for i,row in prior["records"].items()})
    c.need(len(earlier) == 449 and len(set(earlier.values())) == 400,"earlier totals")
    ids = (201,198,197,196,479,481,483)
    t = native.Native(root,kit,tmp,ids)
    cases,scalars = arithmetic.run(t)
    c.need(t.records.keys() == set(ids),"tools")
    for i in ids:
        obj = t.records[i]["objects"][0]
        key = "h"+str(i)
        c.need((key not in earlier) if i >= 479 else earlier[key] == obj,"entry")
        earlier[key] = obj
    runs = [r for item in t.records.values() for r in item["runs"]]
    stats = dict(paths=len(ids),new_paths=3,targets=len(ids)*len(native.TARGETS),calls=len(runs),
                 objects=len({row["objects"][0] for row in t.records.values()}),
                 bytes=sum(x["frame_bytes"] for x in runs),steps=sum(x["steps"] for x in runs),
                 refused=sum(x["negative"] for x in runs),images=len(cases)*6+len(scalars),
                 combined_objects=len(set(earlier.values())),combined_paths=len(earlier))
    return dict(targets=native.TARGETS,assembler=native.DIRECT,records=t.records,cases=cases,
                scalars=scalars,summary=stats)


if __name__ == "__main__":
    root,kit = (Path(p).resolve(strict=True) for p in sys.argv[1:])
    with TemporaryDirectory() as wd:
        result = snapshot(root,kit,Path(wd))
    print(json.dumps(result,sort_keys=True,indent=2,ensure_ascii=False))
