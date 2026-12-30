# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Resolve fixed independent four-module workspaces with actual ARM64 entries."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys

HERE = Path(__file__).resolve().parent
MACHINE = "f8b1d9b083e8a794411c29ed1dadc4012940354911149616b448578439f89d18"
HISTORY = "1f46c0285daeebaa07bb0222b3e2d0ce764006698eb92c7049ba69ad71cc07f8"
LANGUAGE = "a8f833625eb1f671fb660bc602a9d3cfeca82dcb920725adf690194cec0d48d7"


def snapshot(root,kit,tmp,compiler):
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
    elf = json.loads(c.pin(e/"hia_arm64_elf_calls/results.json",
                           "87db7c3f54c18c11a981bfeb73787335def675fdd696568a5bc31ee6e0f5b995"))
    earlier.update({"h"+i:row["objects"][0] for i,row in elf["records"].items()})
    c.need(len(earlier) == 452 and len(set(earlier.values())) == 403,"prior calls")
    cmp = e/"hia_arm64_composite_calls"
    prior = json.loads(c.pin(cmp/"results.json","55e4be9b5590f0bb3dc339b32eacd787451f4a22eb97291d30dd05ee0e09ee3f"))
    earlier.update({"h"+i:row["objects"][0] for i,row in prior["records"].items()})
    c.need(len(earlier) == 462 and len(set(earlier.values())) == 413,"prior calls")
    sys.path.insert(0,str(cmp))
    import frames
    import workspace
    import components
    ids = (201,263,299,306,308,310,478,542,546,547,564,565,566)
    repeat = {i for i in ids if "h"+str(i) in earlier}
    c.need(repeat == {201,299,542,546,547,564},"existing objects")
    tools = frames.create(root,kit,tmp,c,ids)
    translation = workspace.verify(tools)
    packages = components.verify(tools,compiler)
    records = {i:t.records[i] for i,t in tools.items()}
    c.need(all(earlier["h"+str(i)] == records[i]["objects"][0] for i in repeat),"same Linux objects")
    earlier.update({"h"+str(i):r["objects"][0] for i,r in records.items()})
    runs = [run for item in records.values() for run in item["runs"]]
    stats = dict(paths=len(ids),new=len(ids)-len(repeat),targets=len(ids)*len(native.TARGETS),
                 objects=len({row["objects"][0] for row in records.values()}),calls=len(runs),
                 denials=sum(x["denied"] for x in runs),bytes=sum(x["bytes"] for x in runs),
                 steps=sum(x["vm_steps"] for x in runs),max_frame=max(x["bytes"] for x in runs),
                 extended=sum(x["vm_limit"] > 3_000_000 for x in runs),combined_objects=len(set(earlier.values())),
                 combined_paths=len(earlier))
    return dict(targets=native.TARGETS,assembler=native.DIRECT,records=records,summary=stats,
                translation=translation,packages=packages)


if __name__ == "__main__":
    import resource
    for kind,value in ((resource.RLIMIT_CPU,480),(resource.RLIMIT_CORE,0),(resource.RLIMIT_AS,2<<30)):
        resource.setrlimit(kind,(value,value))
    root,kit,compiler = (Path(p).resolve(strict=True) for p in sys.argv[1:])
    with TemporaryDirectory() as wd:
        result = snapshot(root,kit,Path(wd),compiler)
    print(json.dumps(result,sort_keys=True,separators=(",",":")))
