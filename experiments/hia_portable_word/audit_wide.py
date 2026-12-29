# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Reconcile the role inventory with both hosts' compilation and readback receipts."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
EMPTY = sha256(b"").hexdigest()


def need(ok,msg):
    if not ok:
        raise ValueError(msg)


def sha(data):
    return sha256(data).hexdigest()


def run(root):
    products = (HERE/"wide_check.products.sha256").read_bytes()
    need(sha(products)=="dece261727d56efd9d3ae42f04b9c9b0a4f594899e6682a78ec3a8fee6f23b56","receipt set")
    manifest = {v:k for k,v in (s.split() for s in products.decode().splitlines())}
    def read(label):
        x = (HERE/("wide_check."+label)).read_bytes()
        need(sha(x)==manifest[label],label)
        return [line.split() for line in x.decode("ascii").splitlines()]
    roles,receipts,reads = map(read,("corpus.txt","receipts.txt","readbacks.txt"))
    need((len(roles),len(receipts),len(reads))==(62,902,515),"counts")
    names = {r[0] for r in roles}
    need(len(names)==62,"roles")
    plan = (root/"experiments/hia_wide_direct/native.list").read_bytes()
    need(sha(plan)==manifest["input/native.list"] and [r[:-1] for r in roles]==
         [line.split() for line in plan.decode().splitlines()],"role identities")
    images = (HERE/"wide_check.sh").read_text().split("done <<'IMAGES'\n")[1].split("\nIMAGES")[0]
    pins = {}
    for line in images.splitlines():
        tool,image,*text = line.split()
        need(manifest[tool]==image,"tool")
        pins[tool] = text
    it = iter(reads)
    statuses = Counter()
    calls = {}
    startup = []
    for name,task,tool,src,rc,status,untouched,length,out in receipts:
        need(tool in pins and (name in names or name=="bootstrap"),"identity")
        if tool.startswith("arm/"):
            subject,stage,exe,n,a,b = next(it)
            need((subject,stage,exe)==(name,task,tool) and a==b and pins[tool]==[n,a],"readback")
            need((rc=="0" and status==length and int(length)>0) or
                 (rc=="75" and status=="4294967295" and untouched=="1" and length=="0"),"A64 status")
        else:
            need((status,untouched)==("-","-") and rc in ("0","2"),"x64 status")
        need((rc=="0")==bool(int(length))==(out!=EMPTY),"length")
        statuses[rc] += 1
        if name=="bootstrap":
            startup.append((task,tool,src,out))
            continue
        key = (name,task,tool)
        need(key not in calls,"duplicate role action")
        calls[key] = (src,rc,out)
    need(next(it,None) is None and len(startup)==31,"ledger")
    for left,right in zip(startup[:24:2],startup[1:24:2],strict=True):
        target,tool,src,out = left
        need(target==right[0] and tool!=right[1] and left[2:]==right[2:] and out==manifest[target],
             "paired bootstrap")
    need(startup[-1][-1]==manifest["arm/k3"] and startup[-1][0]=="recovery","recovery")
    missing = []
    rejected = []
    for role,profile,source,flat,obj,arm in roles:
        data = (root/"examples/hia_bootstrap"/(role+".hepta")).read_bytes()
        need(sha(data)==source,role)
        def check(task,tool,src,dst,rc="0"):
            need(calls.pop((role,task,tool))==(src,rc,dst),[role,task,tool])
        metered = profile=="HBR1"
        if metered or role=="agent_response_schema":
            rejected.append(role)
            check("original","arm/narrow",source,EMPTY,"75")
        else:
            check("original","arm/narrow",source,source)
        if metered:
            missing.append(role)
            need(arm=="unavailable","metered profile")
            check("original","arm/admit",source,EMPTY,"75")
            check("original","x64/admit",source,EMPTY,"2")
        else:
            need(profile=="ordinary" and len(arm)==64,"ordinary")
        first,rest = data.split(b"\n",1)
        elf = first.rsplit(b" ",1)[0]+b" selfhost_elf\n"+rest
        for mode,text,product in (("f",data,flat),("o",elf,obj)):
            tag = b"HBR1" if metered else b""
            task = mode.upper() if metered else mode
            request = sha(tag+text)
            for arch in ("arm","x64"):
                check(task,arch+"/selector",sha(task.encode()+data),request)
                check(task,arch+"/admit",request,request)
                check(task,arch+"/bounded",request,product)
            if task=="f":
                check(task,"arm/k3",request,arm)
    need(not calls and len(missing)==3 and len(rejected)==4,"consumption")
    return dict(schema="hepta.hia.wide-check.audit.v1",roles=len(roles),narrow_accepted=len(roles)-len(rejected),
                narrow_refusals=rejected,unavailable_arm=missing,receipts=len(receipts),statuses=statuses,
                arm_compiler_readbacks=len(reads),x64_flat=len(roles),x64_elf=len(roles),
                arm_products=len(roles)-len(missing),role_applications_executed=False,
                manifest=sha(products),source_list=sha(plan))


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve(strict=True)),indent=2,sort_keys=True))
