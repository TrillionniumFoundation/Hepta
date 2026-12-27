"""Check the local receipt, ELF text, VM decisions and exact schedule set with the standard library."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
from struct import pack

HERE=Path(__file__).resolve().parent
PIN="6efa82edbf0a5e78ee6afecb7ab80de1f8df1190648a1d16e370f33b08223682"


def check(ok,why):
    if not ok:
        raise ValueError(why)


def digest(data):
    return sha256(data).hexdigest()


def check_decision(row):
    words=row["words"]
    owner,base,cap,p0,n0,p1,n1,p2,n2,k,p3,n3,grants,busy=words
    status=row["value"]
    if (grants|busy)>15:
        check(status==0xffffffff and row["ready"] is None,"malformed masks")
        return
    waiting=False
    ready=0
    held=[]
    current=1
    for i,(ptr,n,max_size) in enumerate(((p0,n0,4096),(p1,n1,4096),(p2,n2,32),(p3,n3,64))):
        good=(0<owner<2**32 and 0<base<=ptr<=ptr+n<=base+cap<2**64 and grants>>i&1
              and n<=max_size and (i!=2 or k+8<=n))
        if not good:
            level=0
        else:
            if any(ptr<end and start<ptr+n and start<end and n for start,end in held):
                current+=1
                held=[]
            if i<2:
                held.append((ptr,ptr+n))
            level=current
            waiting=waiting or busy>>i&1 or current>1
            if not waiting:
                ready|=1<<i
        check(status>>(4*i)&15==level,"group")
        for shift,flag in ((24,not good),(28,good and busy>>i&1),(20,good and waiting)):
            check(status>>(shift+i)&1==bool(flag),"task mask")
    check(row["ready"]==ready==status>>16&15,"ready")


def read():
    raw=(HERE/"evidence.json").read_bytes()
    check(digest(raw)==PIN,"frozen receipt")
    doc=json.loads(raw)
    check(not any(doc[k] for k in ("production_authority","loaded","invoked")),"scope")
    for k,v in doc["scripts"].items():
        check(digest((HERE/k).read_bytes())==v,k)
    ctl=doc["controller"]
    check(digest((HERE/"memory_batch.hepta").read_bytes())==ctl["source_sha256"] and
          ctl["whole_official_smt"] is False,"controller")
    obj,fin=bytes.fromhex(ctl["object_hex"]),bytes.fromhex(ctl["linked_hex"])
    check(digest(obj)==ctl["object_sha256"] and digest(fin)==ctl["linked_sha256"],"ELF identities")
    a,b,n=ctl["object_text_offset"],ctl["linked_text_offset"],ctl["text_size"]
    body=bytearray(obj[a:a+n])
    for pc,target in ctl["calls"]:
        check(body[pc:pc+5]==bytes.fromhex("e800000000"),"call placeholder")
        body[pc+1:pc+5]=pack("<i",target-pc-5)
    check(body==fin[b:b+n] and digest(body)==ctl["text_sha256"],"full text relocation")
    pos=0
    for pc,encoding,op in ctl["listing"]:
        data=bytes.fromhex(encoding)
        check(pos==pc and op and body[pos:pos+len(data)]==data,"instruction coverage")
        pos+=len(data)
    check(pos==n and len(ctl["listing"])==ctl["decoded"],"complete")
    check([x["width"] for x in doc["workers"]]==[1,1,8,1],"worker widths")
    checks=doc["queries"]
    counts=Counter()
    labels=set()
    for item in checks:
        name=item["name"]
        expected="sat" if name.startswith("witness_") else "unsat"
        check(name not in labels and item["z3"]==item["cvc5"]==expected,"query")
        labels.add(name)
        counts[expected]+=1
    check({"controller_to_all_180_final_arrays_and_results","controller_to_four_actual_workers"}<=labels and counts==doc["totals"],"totals")
    timeline=doc["schedules"]
    rows=timeline["classes"]
    alphabet=("AR","AW","BR","BW","CR","DR")
    possible={" ".join(row) for row in permutations(alphabet)
              if all(row.index(c+"R")<row.index(c+"W") for c in "AB")}
    check({k for k,_ in rows}==possible and len(rows)==len(possible)==timeline["count"]==180,"all orders")
    indexes={v for _,v in rows}
    check(indexes==set(range(timeline["distinct"])) and all("interleaving_"+str(k) in labels for k in indexes),
          "all predicate classes")
    for example in doc["vm"]["examples"]:
        check_decision(example)
    return doc


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--example")
    args=cli.parse_args()
    doc=read()
    if args.example:
        result,=[x for x in doc["vm"]["examples"] if x["name"]==args.example]
    else:
        result=dict(text=doc["controller"]["text_size"],instructions=doc["controller"]["decoded"],
                    schedules=doc["schedules"]["count"],classes=doc["schedules"]["distinct"],
                    controllers=doc["vm"]["controllers"],queries=doc["totals"],loaded=False)
    print(json.dumps(result,sort_keys=True))
