"""Bind the two full runs to every .hepta file at a fixed commit, preserving all HOLDs."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess as sp
import sys
assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
here=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve(strict=True)
def git(*args):
    return sp.check_output(["git","-C",str(root),"--no-replace-objects",*args])
assert git("rev-parse","HEAD").strip()==b"1f4cca1f35bd5ee2b93d5c3d8b9e92b676192636"
assert not git("status","--porcelain")
names=git("ls-files","*.hepta").decode().splitlines()
def load(key):
    rows=[json.loads(x) for x in (here/(key+".ndjson")).read_bytes().splitlines()]
    assert len(rows)==len(set(r["path"] for r in rows))
    return {r["path"]:r for r in rows}
old,attempt,correction=map(load,("trial","explicit","retry"))
assert len(names)==405 and set(names)==old.keys()==attempt.keys()
assert len(correction)==2 and set(correction)=={k for k,x in attempt.items() if x["status"]=="HOLD"}
for k,x in correction.items():
    assert x["first_entry"]==attempt[k]["borrowed"]==[["load64le",1048576]]
    assert x["core"]==attempt[k]["core"] and x["sha256"]==attempt[k]["sha256"]
    assert x["borrowed"][0][0] in {"program_read_bias","affine159_q96"}
final={**attempt,**correction}
zero=json.loads((here/"no-code.json").read_bytes())
assert zero["counts"]=={"loan.end":292} and len(zero["instructions"])==42
assert set(zero["instructions"])=={k for k,x in final.items() if x["mapped"]<x["nodes"]}
for k in names:
    a,b=old[k],final[k]
    data=(root/k).read_bytes()
    assert a["sha256"]==b["sha256"]==sha256(data).hexdigest()
    assert a["bytes"]==b["bytes"]==len(data) and b["status"]=="PASS"
    assert b["stage"]=="done" and 0<=b["registers"]<=b["blocks"]
    assert b["ops"]==b["nodes"]>=b["mapped"] and b["object_bytes"]>b["text_bytes"]>0
    for f in ("core","object","text","machine_plan","plan"):
        assert len(bytes.fromhex(b[f]))==32
    missing=zero["instructions"].get(k,[])
    assert b["nodes"]-b["mapped"]==len(set(tuple(v) for v in missing))==len(missing)
    assert all(op=="loan.end" and 0<=f<b["functions"] and 0<=block<b["blocks"] and 0<=o<b["ops"]
               for f,block,o,op in missing)
    if a["status"]=="PASS":
        assert all(a[x]==b[x] for x in ("core","object","text","machine_plan"))
    elif b["borrowed"]:
        assert a["stage"]=="build" and a["core"]==b["core"] and b["borrowed"][0][1]==1048576
    else:
        assert a["stage"]=="source" and b["adapter"] in ("upgrade_core_to_v6","verified composite primitive projection")
        assert (b["core"]==b["original_core"])==(b["adapter"]!="upgrade_core_to_v6")
assert Counter(x["stage"] for x in old.values())=={"done":257,"build":134,"source":14}
rows=list(final.values())
out=dict(files=len(rows),formats=Counter(x["format"] for x in rows),
         unique_core=len(set(x["core"] for x in rows)),unique_object=len(set(x["object"] for x in rows)),
         adapters=Counter(x.get("adapter","unmodified") for x in rows),borrowed=sum(bool(x["borrowed"]) for x in rows),
         totals={k:sum(r[k] for r in rows) for k in ("bytes","functions","blocks","ops","nodes","mapped","registers")},
         no_code=zero["counts"],attempt_pass=[257,403,405])
print(json.dumps(out,sort_keys=True,indent=2))
