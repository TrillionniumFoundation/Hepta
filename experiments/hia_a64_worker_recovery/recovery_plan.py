"""Native A/B selection for the byte-sum artifact delivered by the same device queue."""
from pathlib import Path
import json
import sys
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
DELIVERY=HERE.parent/"hia_a64_worker_delivery"
sys.path[:0]=[str(HERE),str(DELIVERY)]
import delivery_flow as prior
from delivery_plan import (CLI,author,cold,need,canonical,pin,flow)

SCHEDULE="33b6d292d5b22ca1015e41bf44199ce50c1991c2386cd5f0278f31fb11500178"
A=author.SUM_IMAGE
B="f849991ac6f849440ab14af637b135b5adcd5c034d5caa8c30f240af5eadeb7f"
SOURCES={"A":author.SUM_SOURCE,"B":"69e6789d372a398f7729229e1871c0fad4f4ae3b911fe872909a7d57412f6677"}

POLICY="""
def control(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != 131 or length(o) < 2:
        return 4294967295
    op = byte(s,0)
    active = byte(s,1)
    pending = byte(s,2)
    if baseline(s) == False:
        return reject(o)
    valid = candidate(s)
    clean = pending == 45
    if op == 73 and active == 45 and clean:
        return response(o,87,65)
    if op == 80 and active == 65 and clean and valid:
        return response(o,80,66)
    if op == 67 and active == 65 and pending == 66 and valid:
        return response(o,87,66)
    if op == 75 and active == 66 and clean:
        return response(o,87,65)
    if op == 82:
        if clean and (active == 65 or (active == 66 and valid)):
            return response(o,75,active)
        return response(o,87,65)
    if op == 83 and clean:
        if active == 65 or (active == 66 and valid):
            return response(o,88,active)
    return reject(o)

def reject(o:mutbuf) -> u64:
    store(o,0,33)
    return 1

def response(o:mutbuf, action:u64, status:u64) -> u64:
    store(o,0,action)
    store(o,1,status)
    return 2
"""


def policy():
    from tools.generate_hia_artifact_publication import document
    from hepta.hia_agent_assembly import render_assembly
    source=POLICY
    for name,start,identity in (("baseline",3,A),("candidate",67,B)):
        source+=f"\ndef {name}(s:readbuf) -> bool:\n"
        for i,b in enumerate(identity.encode()):
            source+=f"    if byte(s,{start+i}) != {b}:\n        return False\n"
        source+="    return True\n"
    return render_assembly(document(source,"selfhost_exec")).encode()


def scalar(src,slot):
    value=5381 if slot=="A" else 5382
    for byte in src:
        value=((value*33)^byte)&0xffffffff
    return value


def response(value):
    # The stock CLI treats f0's scalar as a transfer count. The resident
    # audit always contains the full scalar even when this exceeds capacity.
    if not 0<value<=1048576:
        return b""
    return bytes([value&255])+b"\xa5"*(value-1)


def prepare(s,linux_policy=None):
    import cli
    linux=linux_policy is not None
    baseline=s.raw["delta-launch"]
    candidate=baseline.replace(b'{"value":5381}',b'{"value":5382}')
    need(pin(baseline)==SOURCES["A"] and pin(candidate)==SOURCES["B"] and
         sum(a!=b for a,b in zip(baseline,candidate,strict=True))==1,"one-byte version change")
    src={"A":baseline,"B":candidate,"policy":policy()}
    products={k:cli.product(source) for k,source in src.items()}
    need(products["A"][0]==s.artifacts["delta"] and pin(products["A"][0])==A and
         pin(products["B"][0])==B,"exact A and B")
    policy_hash=linux_policy if linux else pin(products["policy"][0])
    slots=(HERE/"slot.sh").read_text()
    native="""chmod 500 "$executable"
        code=0
        "./$executable" --audit < "$2" > scalar.out 2> scalar.audit || code=$?
        printf '%03d' "$code"
        cat scalar.audit scalar.out"""
    host='"./$observer" < "$2"'
    slots=slots.replace("@POLICY@",policy_hash).replace("@A@",A).replace("@B@",B)
    slots=slots.replace("@AUDIT@","" if linux else "--audit").replace("@CALL@",host if linux else native)
    files={"slot.sh":slots.encode()}
    lines=["set -eu","umask 077","export LC_ALL=C"]
    if not linux:
        for name,key in (("B","candidate"),("policy","policy")):
            files[key+".hepta"]=src[name]
            lines.extend([f"check {key}.hepta {pin(src[name])} 86",f"check ../source/stage3 {cold.IMAGE} 87",
                          f"../source/stage3 --audit < {key}.hepta > {key} 2> slot.audit",
                          f"check {key} {pin(products[name][0])} 88",f"cat slot.audit {key}"])
        lines.append("chmod 500 policy")
    samples={"empty":b"","one":b"\0","short":b"hia","binary":bytes(range(256)),
             "source":s.raw["beta-launch"][1:],"capacity":bytes(range(256))*4096}
    rows=[]
    state="-"
    pending="-"
    good=True
    def step(tag,op,expected,sample="empty",cut=False):
        nonlocal state,pending
        frame=(op+state+pending+A+(B if good else pin(b"x"))).encode()
        status=48 if expected=="!" else 49 if cut else 0
        lines.extend(["status=0",f"sh slot.sh {op} data-{sample} {'cut' if cut else 'ok'} || status=$?",
                      f'[ "$status" = {status} ] || exit {100+len(rows)}',
                      "printf '%03d' \"$status\""])
        value=None
        if expected[0]=="W":
            state=expected[1]
            if not cut:
                pending="-"
        if expected=="PB":
            pending="B"
        if expected[0]=="X":
            value=scalar(samples[sample],expected[1])
        rows.append([tag,frame.decode(),expected,status,sample,value])
    def batch(tag,slot):
        for key in samples:
            step(tag+"-"+key,"S","X"+slot,key)
    step("uninitialized","S","!")
    step("first","I","WA")
    step("repeat-init","I","!")
    batch("baseline","A")
    step("commit-without-prepare","C","!")
    step("prepare-only","P","PB")
    step("pending-refuses","S","!")
    step("abort-unfinished","R","WA")
    step("after-prepare-interrupt","S","XA","binary")
    step("prepare-before-cut","P","PB")
    step("after-rename-cut","C","WB",cut=True)
    step("partly-published","S","!")
    step("repair-uncommitted","R","WA")
    step("after-publication-interrupt","S","XA","source")
    step("prepare-B","P","PB")
    step("commit-B","C","WB")
    step("confirm-B","R","KB")
    batch("candidate","B")
    step("rollback","K","WA")
    step("confirm-A","R","KA")
    batch("restored","A")
    step("prepare-again","P","PB")
    step("commit-again","C","WB")
    lines.extend(["mv candidate candidate.good","printf x > candidate"])
    good=False
    step("corrupt-active","S","!")
    step("fall-back","R","WA")
    step("corrupt-inactive","P","!")
    step("still-original","S","XA","capacity")
    lines.append("mv candidate.good candidate")
    good=True
    lines.append("printf x > active")
    state="x"
    step("invalid-pointer","S","!")
    step("repair-pointer","R","WA")
    step("read-again","R","KA")
    step("final","S","XA","binary")
    lines.extend(['[ "$(cat active)" = A ] && [ ! -e pending ] || exit 160',"cat active"])
    payload=("\n".join(lines)+"\n").encode()
    if not linux:
        files.update({"data-"+k:v for k,v in samples.items()})
    return SimpleNamespace(src=src,products=products,samples=samples,rows=rows,files=files,driver=payload)


def make(root):
    s,meta=prior.make(root)
    need(pin(canonical(meta))==SCHEDULE,"original two-tool queue")
    stage=prepare(s)
    files,outputs=s.package
    need(not set(stage.files).intersection(files),"private recovery paths")
    files.update(stage.files)
    files["driver"]+=stage.driver
    outputs.update(("candidate","candidate.good","policy","active","pending","next","slot.input","slot.action",
                    "slot.audit","scalar.audit","scalar.out"))
    need(all(b"\x7fELF" not in body for body in files.values()),"no executable upload")
    s.stage=stage
    return s,dict(schema="hepta.hia.worker-recovery-plan.v1",queue=SCHEDULE,rows=stage.rows,
                  inputs={k:[len(v),pin(v)] for k,v in stage.samples.items()},
                  images={k:[len(stage.src[k]),pin(stage.src[k]),len(code),pin(code),len(image),pin(image)]
                          for k,(image,code) in stage.products.items()},
                  inventory=flow.inventory(s,files),slot=pin(stage.files["slot.sh"]))


if __name__=="__main__":
    s,plan=make(Path(sys.argv[1]).resolve())
    print("PLAN",pin(canonical(plan)),plan["inventory"]["driver"],len(plan["rows"]),flush=True)
    print(plan["images"])
