"""Counter-only replay. No Hepta imports, process creation or native library use."""
from hashlib import sha256
from pathlib import Path
from struct import pack
import json
import re

HERE=Path(__file__).resolve().parent
STATIC=HERE.parent/"native-resume-image"
PREVIOUS="0d9340677de5cf003c2a1d5127a1b51e6bbdfb88d4505474930035536cddd708"
IMAGE="68d6b43ef5cbaf3ca8e00925ee01925e66bf3e5cb1e3646c9ef131316a21ec59"

def need(ok,msg):
    if not ok:
        raise ValueError(msg)

def sha(b):
    return sha256(b).hexdigest()

def check(k,amount):
    record=json.loads((HERE/(k+".json")).read_bytes())
    result=record["result"]
    reference=(STATIC/(k+".json")).read_bytes()
    baseline=json.loads(reference)
    oracle=json.loads((STATIC/("oracle-"+k+".json")).read_bytes())
    emission=json.loads((STATIC/"image.json").read_bytes())
    need(record["kind"]==k and record["static"]==PREVIOUS and record["core"]==baseline["core"]==emission["core"]
         and record["image"]==emission["link"]["image"]==IMAGE and record["compiler"]==emission["compiler"]
         and record["entry"]=="resume_pages" and record["helper"]==sha((HERE/"child.py").read_bytes())
         and not record["user_target_loaded"] and not record["whole_310_approved"],"authority")
    need(record["read_only_inputs"]==4 and record["guard_pages"]==16 and record["address_space"]==256<<20
         and record["cpu_seconds"]==record["wall_seconds"]==5 and record["native_bytes"]==1<<20,"budget")
    need(result["source"]==baseline["source"] and result["fixed_ledger"]==sha(reference) and
         result["terminal"]==baseline["terminal"]==oracle["terminal"] and result["transcript"]==oracle["transcript"]
         and result["steps"]==result["distinct_processes"]==len(result["ledger"])==amount==oracle["pairs"],
         "transcript and process inventory")
    controls=result["refusals"]
    allocation={"allocation_"+str(i) for i in range(1,11)}
    need(len(controls)==15 and set(controls)==set(baseline["refusals"])-allocation and
         set(result["unsupported_native_faults"])==allocation and
         result["preload_refusals"]==["frame identity","frame identity","ledger identity","image identity","case"],
         "negative inventory")
    for name,(code,frame,response) in controls.items():
        need(code==baseline["refusals"][name][0] and code>=40 and
             response==sha(pack("<Q",code)+b"\xa5"*(4<<20)),"negative byte result")
        if name.startswith("short_"):
            need(frame==baseline["ledger"][0][6],"short-page contents")
    service=[]
    for n,(row,positive) in enumerate(zip(result["ledger"],baseline["ledger"],strict=True),1):
        step,code,request,reply,checkpoint=row
        need(step==positive[0]==n and code==positive[1] and request==positive[6] and checkpoint==positive[7]
             and re.fullmatch("[a-f0-9]{64}",reply) and (code==0)==(n==amount),"positive inventory")
        if code in (2,3):
            service.append((step,code))
        if n==3:
            need(checkpoint==result["checkpoint_sha"] and result["restored_step"]==4,"checkpoint")
    need(service==[(t["ordinal"],t["code"]) for t in baseline["services"]] and
         result["official_page_digests"]==baseline["services"][1]["payloads"],"formal page readback")
    return dict(steps=amount,application_refusals=len(controls),preload_refusals=len(result["preload_refusals"]),
                terminal=result["terminal"],service_steps=service,transcript=result["transcript"])

def main():
    manifest=(STATIC/"SHA256SUMS").read_bytes()
    need(sha(manifest)==PREVIOUS,"reference inventory")
    for line in manifest.decode().splitlines():
        digest,name=line.split("  ")
        need(sha((STATIC/name).read_bytes())==digest,"pinned dependency")
    cases={k:check(k,n) for k,n in (("general",35),("control",24))}
    return dict(cases=cases,total_native_calls=sum(t["steps"]+t["application_refusals"] for t in cases.values()),
                total_preload_refusals=sum(t["preload_refusals"] for t in cases.values()),reexecuted=False)
if __name__=="__main__":
    print(json.dumps(main(),indent=2,sort_keys=True))
