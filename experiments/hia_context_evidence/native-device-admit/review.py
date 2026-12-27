"""Check the frozen receipt or evaluate scalar host claims through the official HIA Core VM."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
import sys

HERE=Path(__file__).resolve().parent
PIN="293bcbb783d0ecdb77f6acc36a1b6df85eeb6ed807494a6044da4c7ea537a84d"
TARGET=(1,2,2,2,3,3,4,5,6,7)
PAGE=(4096,4096,16384,65536,4096,16384,16384,16384,16384,4096)
STATUS=("rejected","new_release","approved_rollback","already_committed")


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def decide(words):
    """Executable integer specification for reviewing one projected claim."""
    require(len(words)==25 and all(type(x) is int and 0<=x<1<<64 for x in words),"25 unsigned words")
    (slot,target,page,abi,artifact,bundle,now,last,issued,expires,lease,flags,
     seq,current,previous,highest,incoming,version,floor,claimed,action,role,permit,content,anchor)=words
    if not (1<=slot<=10 and TARGET[slot-1]==target==abi==artifact and PAGE[slot-1]==page):
        return 0
    if not (bundle==7 or bundle==6 and target!=6):
        return 0
    if not (max(issued,last)<=now<min(lease,expires) and flags==255 and seq==floor and action==role):
        return 0
    if seq==0:
        valid=current==previous==highest==0
    elif seq==1:
        valid=previous==0 and current==highest>0
    else:
        valid=0<min(current,previous)<max(current,previous)==highest
    if not valid:
        return 0
    if incoming==seq and seq and version==current and anchor==2 and content==1:
        if current==highest:
            return 3 if (action,permit)==(1,0) and claimed<current else 0
        return 3 if (action,permit)==(2,1) and claimed==highest else 0
    if not (incoming==seq+1 and claimed==highest and anchor==1):
        return 0
    if (action,permit,content)==(1,0,3) and version>highest:
        return 1
    if (action,permit,content)==(2,1,2) and 0<version==previous<current:
        return 2
    return 0


def verify():
    raw=(HERE/"evidence.json").read_bytes()
    require(digest(raw)==PIN,"receipt digest")
    e=json.loads(raw)
    require(not any(e[k] for k in ("loaded","invoked","production_authority")),"scope")
    for k,pin in e["scripts"].items():
        require(digest((HERE/k).read_bytes())==pin,"script "+k)
    require(digest((HERE/"device_admit.hepta").read_bytes())==e["sources"]["device_admit.hepta"],"HIA source")
    d=e["admit"]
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
    vm=e["vm"]
    require(len(vm["eligible"])==19 and vm["groups"]["unsigned_archive_alone"]==19 and
            sum(vm["groups"].values())==sum(vm["outcomes"].values())==vm["cases"]==2413,"VM totals")
    require(not vm["host_authentication_reperformed"] and not vm["physical_device"],"scope")
    for sample in vm["examples"]:
        require(decide(sample["words"])==sample["result"],"word semantics")
    for x in vm["targets"].values():
        require(x["four_request_sequences"]==81 and not x["complete_rewind_detected"]
                and not x["restoration_implemented"],"floor scope")
        require([(a["decision"],a["sequence"],a["version"],a["peak"]) for a in x["history"]]
                ==[(1,1,1,1),(1,2,2,2),(2,3,1,2)],"approval order")
    return e


def vm(args,e):
    helper=args.borrow/"profile_v5.py"
    require(digest(helper.read_bytes())==e["sources"]["profile_v5.py"],"source checkout helper")
    sys.path.insert(0,str(args.borrow.resolve(strict=True)))
    from profile_v5 import setup
    args.solver_dir=HERE
    tool,guard=setup(args)
    from hepta.hia_program_runtime import execute_program
    program=tool.assemble_program((HERE/"device_admit.hepta").read_bytes())
    require(program.sha256==e["admit"]["core_sha256"],"canonical Core")
    require(all(0<=x<1<<64 for x in args.words),"25 unsigned 64-bit words")
    r=execute_program(program,"device_admit",args.words,max_steps=187,max_heap_bytes=0)
    require(r["status"]=="returned" and r["steps"]==187 and not any(r["resources"].values()),"bounded VM")
    guard()
    require(decide(args.words)==r["result"],"VM and integer specification agree")
    return dict(vm_only=True,execution_authorized=False,result_u32=r["result"],decision=STATUS[r["result"]])


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    mode=cli.add_mutually_exclusive_group()
    mode.add_argument("--words",type=lambda x:int(x,0),nargs=25)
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
        output=dict(eligible=len(data["vm"]["eligible"]),vm=data["vm"]["cases"],dual=data["dual_counts"],
                    bytes=data["admit"]["meta"]["text_size"],instructions=data["admit"]["decoded"],
                    physical_device=False,execution_authorized=False)
    print(json.dumps(output,sort_keys=True))
