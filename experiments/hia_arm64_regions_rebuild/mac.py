# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Run the exact compiler upgrade on Apple Silicon. No arbitrary app entry."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import platform
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import fixed as k
from probe_groups import positive,groups,records


def native(darwin):
    for name,key in {
        "mac_replay.py":"34d29ddad28e37b68aab31c1a97e3e272cfc5df1da796faf94544c3cafebc87b",
        "driver.c":"434822d3dd6379b72babbea787250c09605145998d76a9d4f2a0262230a163b3",
        "cross.c":"b33423c237305d1c3fc781335406a621cfb06615164f50fdbb9a30bec7cf72d6",
        "io.h":"b134b60a0b43129394f780017936c3b63c9e6979475adc4c1f595ae90462481d",
        "sample.c":"d1a07c10083e91e883b1c6f5eddfab1cbbd490bf90b913f7d7b4a4a18764f1ad",
    }.items():
        k.pinned(darwin/name,key)
    sys.path.insert(0,str(darwin))
    import mac_replay
    return mac_replay


class Frames:
    """New host sections, shared read-only targets."""
    def __init__(self,seed,out):
        self.seed=seed
        self.out=out

    def __truediv__(self,name):
        return (self.seed if name.endswith(".cross") else self.out)/name


def compiler_upgrade(mac,seed,compiler,out):
    k.check(platform.system()=="Darwin" and platform.machine()=="arm64","Apple Silicon required")
    new=k.pinned(compiler,k.SOURCE)
    old={n:k.pinned(seed/n,key) for n,key in mac.PINS.items()}
    out.mkdir(mode=0o700)
    before=out/"before"
    mac.call(mac.FLAGS+[mac.HERE/"driver.c",seed/"self.o","-o",before])
    for name,key in (("mac.self",k.MAC_SELF),("linux.self",k.SELF)):
        frame=k.replace(old[name],new,key)
        (out/name).write_bytes(frame)
        image=mac.invoke(before,frame)
        k.check(k.digest(image)==(k.MAC_OBJ if name=="mac.self" else k.HIA),name)
        if name=="mac.self":
            (out/"self.o").write_bytes(image)
    # Use the unchanged verifier in this process with only the three
    # updated identities. Restore even on failure.
    pins,outputs=mac.PINS,mac.OUTPUT
    try:
        mac.PINS=dict(pins,**{"self.o":k.MAC_OBJ,"mac.self":k.MAC_SELF,"linux.self":k.SELF})
        mac.OUTPUT=dict(outputs,**{"mac.self":k.MAC_OBJ,"linux.self":k.HIA})
        report,cross=mac.build(Frames(seed,out),out/"linked")
    finally:
        mac.PINS,mac.OUTPUT=pins,outputs
    tool=cross.parent/"hia"
    for name in ("mac.self","linux.self"):
        k.check(k.digest(mac.invoke(tool,old[name]))==outputs[name],"prior image "+name)
    return report,before,cross,tool


def new_images(mac,region,inputs,old,tool):
    rows=[r for r in k.cases(region) if r["old"]!=r["new"]]
    samples=list(records(k.pinned(inputs/"delta.bin",k.DELTA)))
    k.check(len(samples)==len(rows)==38,"new accepted")
    ledger=sha256()
    for s,r in zip(samples,rows):
        k.check(k.digest(s)==r["source"] and (r["old"],r["new"])==(75,0),r["path"])
        mac.invoke(old,s,2)
        data=mac.invoke(tool,s)
        k.check(k.digest(data)==r["image"] and len(data)==r["image_bytes"] and
                k.digest(data[8192:8192+r["text_bytes"]])==r["text"],r["path"])
        ledger.update(sha256(s).digest()+sha256(data).digest())
    return dict(accepted=len(rows),previous_rejections=len(rows),ledger=ledger.hexdigest())


def calls(mac,region,inputs,tool,out):
    expected=json.loads((HERE/"groups.json").read_bytes())
    examples=positive(inputs,region,lambda s:mac.invoke(tool,s))
    batches=list(groups(examples))
    k.check(len(batches)==len(expected)==5,"groups")
    counts=Counter()
    ledger=sha256()
    for i,(request,_,rows) in enumerate(batches):
        obj=mac.invoke(tool,request)
        identity=dict(request=k.digest(request),object=k.digest(obj),cases=[r["case"] for r in rows])
        k.check(expected[i]==identity,("reference group",i))
        f=out/("group%d.o"%i)
        f.write_bytes(obj)
        program=f.with_suffix("")
        mac.call(mac.FLAGS+[HERE/"normal.c",f,"-o",program])
        for slot,r in enumerate(rows):
            answer=mac.call([program,str(slot),r["category"]])
            k.check(k.digest(answer)==r["stdout"] and len(answer)==r["size"],r["case"])
            ledger.update(bytes([r["case"]])+sha256(answer).digest())
            counts[r["category"]]+=1
    return dict(calls=counts,linux_images=97,nonexecuted_bounds=27,objects=len(batches),
                native_normal_ledger=ledger.hexdigest())


def main(darwin,seed,requests,compiler,region,inputs,out):
    mac=native(darwin)
    report,old,cross,tool=compiler_upgrade(mac,seed,compiler,out)
    report["delta"]=new_images(mac,region,inputs,old,tool)
    report["memory"]=calls(mac,region,inputs,tool,out)
    report.update(mac.replay(cross,requests,out/"linked"))
    print(json.dumps(report,indent=2,sort_keys=True))


if __name__=="__main__":
    main(*(Path(s).resolve() for s in sys.argv[1:]))
