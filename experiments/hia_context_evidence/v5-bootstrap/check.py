"""Reconcile direct emission and observed B/M generations with prior independent installations."""
import json
from pathlib import Path
from hashlib import sha256
import sys
assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
here=Path(__file__).resolve().parent
def load(file):
    return json.loads((here/file).read_bytes())
out=load("stages.json")
old=load("first-hold.json")
assert all(out[k]==old[k] for k in old if k not in ("negative","programs","stages"))
assert not old["negative"] and not old["programs"]
d=out["stages"]
assert set(old["stages"])==set(d)-{"M3"} and all(v==d[k] for k,v in old["stages"].items())
assert (out["assigned"],out["operations"],out["text_bytes"],out["object_bytes"])==(1519,8057,666093,719408)
for h in "ab":
    r=load("../integrated-pair/host-"+h+".json")["cold"]
    pins=r["generation_sha256"]+r["modified_generation_sha256"]
    parent=out["seed_sha256"]
    for label,pin in zip(("B1","B2","B3","M1","M2","M3"),pins,strict=True):
        item=d[label]
        assert item["parent"]==parent and item["sha256"]==pin and not item["forbidden"]
        assert item["size"]==628108 and out["core"]!=pin
        assert item["input"]==(out["source"] if label[0]=="B" else d["M1"]["input"])
        parent=pin
assert d["M1"]["input"]!=out["source"] and len(set(pins))==3
assert len(out["negative"])==18 and len(set(out["negative"].values()))==1
sample=load("sample.json")
assert sample["original"]==out["programs"]["B0"]==out["programs"]["B3"]
assert sample["modified"]==out["programs"]["M3"]!=sample["original"]
assert sample["changed_offset"]==7 and sample["calls"]==3*len(sample["matched"])==51
cases=[b"",b"HIA native bootstrap",bytes(range(256))*4,*[bytes((j*53+23)%256 for j in range(n))
                                                     for n in (1,7,8,15,16,31,32,63,64,65,4095,4096,4097,32768)]]
for row,raw in zip(sample["matched"],cases,strict=True):
    assert row["size"]==len(raw) and row["sha256"]==sha256(raw).hexdigest()
    v=5381
    for byte in raw:
        v=(((v<<5)+v)^byte)%(2**32)
    assert v==row["result"] and v%256==row["byte"]
native=load("native.json")
assert native["probe"]==sha256((here/"native_probe.py").read_bytes()).hexdigest()
assert native["child"]==load("../general-stdio/observed.json")["hepta"]
assert native["base"]==load("../integrated-pair/host-a.json")["hepta"]
assert native["cases"][0]["object_sha256"]==load("../general-stdio/observed.json")["candidate"]["object_sha256"]
for row,expected in zip(native["cases"][:-1],(6,5,4,2),strict=True):
    calls=row["calls"]
    assert calls["validate"]==3 and calls["witness"]==6
    assert calls["_Function.operation"]==2*row["nodes"]==expected*2
assert native["cases"][-1]["admissible"]==["stack","r12","r13","r14","r15"]
print("PASS",len(d),len(out["negative"]),sample["calls"],sum(c["calls"].get("invoke",0) for c in native["cases"]))
