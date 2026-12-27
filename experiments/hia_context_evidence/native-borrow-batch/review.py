"""Offline receipt and FIFO review, or bounded VM-only HIA batch evaluation."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
from struct import pack
import sys

HERE=Path(__file__).resolve().parent
PIN="80ed01ba45f85c138bf955f0dcf878fb7731daf8d245abd2a2210e61ec7e1ee7"
I=range(4)


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def decode(value):
    if value==0xffffffff:
        return {"malformed_busy":True}
    waves=[value>>(i*4)&15 for i in I]
    groups=[[i for i in I if waves[i]==j] for j in range(1,max(waves)+1)]
    state={k:[i for i in I if value&(1<<(start+i))]
           for k,start in zip(("ready","pending","invalid","external_busy"),(16,20,24,28))}
    require(max(waves)<=4 and all(groups) and not set(state["ready"])&set(state["pending"]) and
            [i for g in groups for i in g]==state["ready"]+state["pending"] and
            state["invalid"]==[i for i in I if waves[i]==0] and
            set(state["external_busy"])<=set(state["pending"]),"well-formed task states")
    return dict(groups=groups,**state)


def graphs():
    # Independent recurrence. The next rank cannot precede the last accepted
    # task or coincide with any earlier conflicting task.
    for valid in range(16):
        possible=[(i,j) for i,j in combinations(I,2) if (1<<i)&valid and (1<<j)&valid]
        for bits in range(1<<len(possible)):
            e=tuple(p for k,p in enumerate(possible) if (1<<k)&bits)
            ranks=[]
            for i in I:
                earliest=max([1,*ranks,*[ranks[j]+1 for j,k in e if i==k]])
                ranks.append(earliest if valid&(1<<i) else 0)
            yield valid,e,ranks


def verify():
    raw=(HERE/"evidence.json").read_bytes()
    require(digest(raw)==PIN,"receipt digest")
    e=json.loads(raw)
    require(not any(e[k] for k in ("loaded","invoked","production_authority")),"scope")
    for k,pin in e["scripts"].items():
        require(digest((HERE/k).read_bytes())==pin,"script "+k)
    require(digest((HERE/"borrow_batch.hepta").read_bytes())==e["sources"]["borrow_batch.hepta"],"HIA source")
    d=e["batch"]
    require(d["whole_official_smt"] is False,"separate scope")
    obj,linked=bytes.fromhex(d["object_hex"]),bytes.fromhex(d["linked_hex"])
    require(digest(obj)==d["object_sha256"] and digest(linked)==d["linked_sha256"],"ELF")
    m=d["meta"]
    start,off,size=m["object_text_offset"],m["linked_text_offset"],m["text_size"]
    old=bytearray(obj[start:start+size])
    for name,r in e["individual"].items():
        a,b=m["function_spans"][name]
        require(digest(old[a:b])==r["private_sha256"] and r["official"]["status"]=="smt_validated"
                and [item["result"] for item in r["official"]["checks"]]==["sat"]+["unsat"]*4,"helper")
    for pc,target in m["calls"]:
        require(old[pc:pc+5]==bytes.fromhex("e800000000"),"call placeholder")
        old[pc+1:pc+5]=pack("<i",target-pc-5)
    body=linked[off:off+size]
    require(old==body and digest(body)==m["text_sha256"],"all relocations")
    pos=0
    for pc,h,op in d["listing"]:
        data=bytes.fromhex(h)
        require(pos==pc and body[pc:pc+len(data)]==data and op,"instruction")
        pos+=len(data)
    require(pos==size and len(d["listing"])==d["decoded"],"whole .text")
    counts=Counter()
    for q in e["queries"]:
        expect="sat" if q["name"].startswith("witness_") else "unsat"
        require(digest(q["smt2"].encode())==q["query_sha256"] and q["z3"]==q["cvc5"]==expect,"query")
        counts[expect]+=1
    require(dict(counts)==e["dual_counts"],"solver totals")
    expected={(v,edges):rank for v,edges,rank in graphs()}
    actual={(r["valid"],tuple(map(tuple,r["edges"]))):r["waves"] for r in e["finite"]["fields"]}
    require(expected==actual and len(expected)==113,"all graphs")
    for sample in e["vm"]["examples"]:
        require(decode(sample["result_u32"])==sample["decision"],"decoded VM schedules")
    return e


def vm(args,e):
    helper=args.borrow/"profile_v5.py"
    require(digest(helper.read_bytes())==e["sources"]["profile_v5.py"],"source checkout helper")
    sys.path.insert(0,str(args.borrow.resolve(strict=True)))
    from profile_v5 import setup
    args.solver_dir=HERE
    tool,guard=setup(args)
    from hepta.hia_program_runtime import execute_program
    program=tool.assemble_program((HERE/"borrow_batch.hepta").read_bytes())
    require(program.sha256==e["batch"]["core_sha256"],"canonical Core")
    require(all(0<=x<1<<64 for x in args.words),"eleven unsigned 64-bit words")
    r=execute_program(program,"borrow_batch",args.words,max_steps=780,max_heap_bytes=0)
    require(r["status"]=="returned" and r["steps"]==780 and not any(r["resources"].values()),"bounded VM")
    guard()
    return dict(vm_only=True,task_execution=False,result_u32=r["result"],decision=decode(r["result"]))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    mode=cli.add_mutually_exclusive_group()
    mode.add_argument("--words",type=lambda x:int(x,0),nargs=11)
    mode.add_argument("--example")
    mode.add_argument("--query")
    cli.add_argument("--borrow",default=HERE.parent/"v5-borrow-proof",type=Path)
    cli.add_argument("--checkout",type=Path)
    args=cli.parse_args()
    data=verify()
    if args.query:
        q,=[item for item in data["queries"] if item["name"]==args.query]
        print(q["smt2"],end="")
        raise SystemExit
    if args.words:
        require(args.checkout is not None,"--checkout required for VM evaluation")
        output=vm(args,data)
    elif args.example:
        output,=[item for item in data["vm"]["examples"] if item["name"]==args.example]
    else:
        output=dict(graphs=data["finite"]["graphs"],graph_busy=data["finite"]["graph_busy_cases"],
                    full_vm=data["vm"]["cases"],dual=data["dual_counts"],bytes=data["batch"]["meta"]["text_size"],
                    instructions=data["batch"]["decoded"])
    print(json.dumps(output,sort_keys=True))
