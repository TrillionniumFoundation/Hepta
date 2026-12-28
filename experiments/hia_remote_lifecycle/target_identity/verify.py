"""Check the retained Worker object identities and the common A64 body offline."""
import argparse
import json
from pathlib import Path
import sys
import z3 as z
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parents[2])]
from build import PINS,TEXT,CALLER,expected,sha,require
from hepta.hia_arm64_object_machine import execute_arm64_scalar


def review(receipt, producer, originals=None):
    require(producer["status"] == "PASS" and producer["route"] == "arm64-objects"
            and producer["target_native_calls"] == 0 and producer["check_count"] == 88)
    require(set(receipt) == set(PINS))
    for name,pin in PINS.items():
        ids = [v for k,v in producer["files"].items() if k.endswith("-"+name+"/object.o")]
        require(ids == [pin]*8)
        r = receipt[name]
        b,o = r["build"],r["observation"]
        require(b["target"] == name and b["object_sha256"] == pin and b["target_executed"] is False
                and b["caller_sha256"] == sha(CALLER.read_bytes()) and b["text_sha256"] == sha(TEXT)
                and o["sha256_before_and_after"] == b["linked_sha256"]
                and b["expected"] == o["stdout"] == expected() and o["runs"] == 2
                and o["repeat_equal"] is True)
        if name == "android":
            require(o["temp_removed"] is o["usb_reported"] is o["single_ready"] is True
                    and o["arch"] == "aarch64" and o["ro.build.version.sdk"] == "36")
        else:
            require(o["arch"] == "arm64")
        if originals:
            obj = (originals/(name+".o")).read_bytes()
            final = (originals/("id-"+name)).read_bytes()
            require(sha(obj) == pin and obj.count(TEXT) == 1 and len(final) == b["bytes"]
                    and sha(final) == b["linked_sha256"] and final.count(TEXT) == 1
                    and final.index(TEXT) == b["file_offset"])


def prove():
    ctx = z.Context()
    regs = tuple(z.BitVec("x"+str(i),64,ctx=ctx) for i in range(31))
    sp = z.BitVec("sp",64,ctx=ctx)
    run = execute_arm64_scalar(TEXT,z,ctx,regs,sp,lambda:None)
    valid = z.And(z.UGE(sp,576),sp & 15 == 0)
    tests = dict(result=run["result"] != regs[0] & 255,
                 abi=run["abi_fault"],termination=run["termination_fault"],stack=run["memory_fault"])
    def query(claim):
        solver = z.Solver(ctx=ctx)
        solver.set(timeout=10000)
        solver.add(valid,claim)
        return solver.check()
    require(query(run["result"] != regs[0]) == z.sat)
    for claim in tests.values():
        require(query(claim) == z.unsat)
    return dict(assumption="16-byte aligned SP with 576 accessible bytes below, modelled A64 semantics",
                unsat=sorted(tests),full_x0_identity="sat counterexample",text_sha256=sha(TEXT),
                instructions=run["instructions_executed"],stack_bytes=run["stack_bytes"],solver=z.get_version_string())


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--originals",type=Path)
    args = p.parse_args()
    receipt = json.loads((HERE/"receipt.json").read_bytes())
    producer = json.loads((HERE.parent/"arm64-objects.json").read_bytes())
    review(receipt,producer,args.originals)
    print(json.dumps(dict(prove(),checked_originals=bool(args.originals),target_calls_recorded=4096,
                     executed_by_checker=False,deployment_authority=False),indent=2,sort_keys=True))
