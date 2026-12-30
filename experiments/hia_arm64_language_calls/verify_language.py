# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Use fixed Runtime sources, never emit or call an unreviewed request."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
INDEX = "9f6032ea5a4a2f01d22feaae050e218c36cb0d1418fcf1add5b9e622300daa1a"
MACHINE = "f8b1d9b083e8a794411c29ed1dadc4012940354911149616b448578439f89d18"
HISTORY = "1f46c0285daeebaa07bb0222b3e2d0ce764006698eb92c7049ba69ad71cc07f8"
TEXT = "a93ca67bad59701ea9de5d9027871c8ae07eb19c001298208edec92ad397bc61"
PROFILE = "5f8653fcf593c2cb511aea85c1a409f430e25946a22f045491d4e25ac2357be2"


def load(c,path,key):
    c.pin(path,key)
    return runpy.run_path(str(path))


def snapshot(root,runtime,kit,tmp,details):
    e = root/"experiments"
    mach = e/"hia_arm64_machine_calls"
    sys.path[:0] = [str(HERE),str(mach),str(e/"hia_arm64_link_calls"),str(e/"hia_arm64_cold_start")]
    import verify as c
    c.pin(mach/"verify_machine.py",MACHINE)
    import verify_machine as old
    c.pin(e/"hia_arm64_link_calls/native.py",old.LINK)
    import native
    import tables
    earlier = old.prior(c,e)
    controls = json.loads(c.pin(mach/"results.json",HISTORY))
    earlier.update({"h"+i:row["objects"][0] for i,row in controls["records"].items()})
    c.need(len(earlier) == 415 and len(set(earlier.values())) == 373,"earlier records")
    rows = map(json.loads,c.pin(e/"hia_arm64_runtime_targets/runtime.jsonl",INDEX).splitlines())
    lookup = {i:r for i,r in zip((i for i in range(796) if i not in (237,241)),rows,strict=True)}
    ids = tables.TEXT|tables.CODECS
    c.need(len(ids) == 25 and all("r"+str(i) not in earlier for i in ids),"new paths")
    t = native.Native(root,kit,tmp,())
    t.root = runtime
    t.approved = {i:lookup[i] for i in ids}
    tables.text(t,load(c,e/"hia_runtime_text_entries/cases.py",TEXT))
    tables.numeric(t,load(c,e/"hia_runtime_profile_replay/samples.py",PROFILE))
    c.need(t.records.keys() == ids,"coverage")
    all_runs = [run for record in t.records.values() for run in record["runs"]]
    new = {v["objects"][0] for v in t.records.values()}
    prior = set(earlier.values())
    c.need(all(any(not x["negative"] for x in r["runs"]) for r in t.records.values()),"positive inputs")
    receipts = {}
    for i,row in t.records.items():
        digest = c.digest(json.dumps(row,sort_keys=True,separators=(",",":")).encode())
        counts = [sum(run["negative"] == denied for run in row["runs"]) for denied in (False,True)]
        receipts[i] = dict(positive=counts[0],negative=counts[1],digest=digest,object=row["objects"][0])
    stats = dict(paths=len(ids),objects=len(new),additional=len(new-prior),targets=len(ids)*len(native.TARGETS),
                 calls=len(all_runs),transfers=sum(bool(x.get("upstream")) for x in all_runs),
                 positive=sum(not x["negative"] for x in all_runs),negative=sum(x["negative"] for x in all_runs),
                 steps=sum(x["steps"] for x in all_runs),bytes=sum(x["frame_bytes"] for x in all_runs),
                 combined_objects=len(prior|new),combined_paths=len(earlier)+len(ids))
    return dict(assembler=native.DIRECT,targets=native.TARGETS,summary=stats,records=t.records if details else receipts)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    for name in ("root","runtime","kit"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--details",action="store_true")
    args = cli.parse_args()
    with TemporaryDirectory() as wd:
        result = snapshot(args.root.resolve(strict=True),args.runtime.resolve(strict=True),args.kit.resolve(strict=True),
                          Path(wd),args.details)
    print(json.dumps(result,sort_keys=True,indent=2))
