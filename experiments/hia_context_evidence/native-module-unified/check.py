"""Independent offline packet and corpus checks, no Hepta imports or subprocesses."""
from base64 import b64encode
from collections import Counter
import json
from pathlib import Path
import sys
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import HERE,HAND,need,sha,pretty,compact,cli,support,load
from exercise import cases,CORE,ENTRY,HEAP,STEPS
from native import RECEIPT
from restrict import REFERENCE

SEQUENCE=["authorize_frames","joint_joined","admit_f0","make_frames"]
DEPTH={20:0,21:0,22:0,23:0,11:0,12:0,30:2,31:2,33:2,4294967283:3,4294967285:3,0:4,3:4}


def read(name,pin=None):
    path=HERE/(name+".json")
    raw=path.read_bytes()
    doc=json.loads(raw)
    need(pretty(doc)==raw and (pin is None or sha(raw)==pin),"report "+name)
    return doc


def packet(tag,runner,status,data):
    args=[b64encode(b).decode("ascii") for b in data]
    return compact(dict(arguments=args,artifact_sha256=tag,runner_sha256=runner,
                   schema="hepta.hia.byte-observation.v1",core_sha256=CORE,function=ENTRY,
                   abi_status=0,core_status=status,complete=True))+b"\n"


def run(args):
    _,_,trials,_,info=support(args)
    parent=info[3][5]
    expected=cases(SimpleNamespace(info=info,trials=trials),args)
    independent=load(args.admit_dir/"review.py")
    build,vm,native,upper=map(read,("build","vm","native","upper"))
    private,candidate=read("private",RECEIPT),read("candidate",REFERENCE)
    need(build["core"]==vm["program"]==native["core_sha256"]==private["core"]==candidate["core_sha256"]==CORE
         and native["runner_sha256"]==parent.RUNNER and native["checkout"]==parent.CHECKOUT and
         private["reference"]==REFERENCE and native["private_link"]==RECEIPT and
         private["object"]==candidate["object_sha256"] and private["abi"]["dynamic_exports"]==[ENTRY] and
         candidate["foreign_buffer_exports"]==[[ENTRY,16384]],"identities")
    need(all(r["generated_target_invoked"] is False for r in [native,upper,vm]) and native["installed"] is False
         and vm["max_heap"]==HEAP and vm["max_steps"]==STEPS and native["memory_bytes"]==256<<20
         and native["timeout_seconds"]==5 and vm["reference_inventory"]==HAND,"limits")
    cores={}
    peaks={"steps":0,"bytes":0}
    official=[]
    for (name,inputs,status,outputs),row,nr in zip(expected,vm["records"],native["records"],strict=True):
        depth=DEPTH[status]
        need(row["name"]==name and row["status"]==status and row["events"]==SEQUENCE[:depth]
             and row["input_sha256"]==list(map(sha,inputs)) and row["output_sha256"]==list(map(sha,outputs))
             and (not status or inputs[2:]==outputs),"VM observation "+name)
        detail={}
        if depth>=3:
            core,_,error=independent.reconstruct(*inputs[:2])
            raw=independent.wire(core)
            detail=dict(input_core_sha256=sha(raw),input_core_bytes=len(raw))
            cores[name]=detail["input_core_sha256"]
            if depth==3:
                need(independent.CODES[error]==status,"rejection")
                detail.update(refusal=error)
            else:
                need((error=="E_HIA_CALL" and name=="declared_two_actual_one" and status==3) or
                     (error is None and status==0),"declared ABI")
                detail.update(formal_core=sha(compact(core)))
        need({k:v for k,v in row.items() if k not in ("name","status","events","input_sha256",
             "output_sha256","resources","steps")}==detail,"independent Core "+name)
        r=row["resources"]
        need(all(v==0 for k,v in r.items() if k.startswith("live_")) and 0<=r["peak_bytes"]<=HEAP and
             r["allocation_attempts"]==r["allocations"]==r["frees"]==r["owners_created"]==r["owners_dropped"]
             and r["loans_started"]==r["loans_ended"] and 0<row["steps"]<=STEPS,"balance "+name)
        peaks=dict(steps=max(peaks["steps"],row["steps"]),bytes=max(peaks["bytes"],r["peak_bytes"]))
        def observation(image):
            response=packet(image,parent.RUNNER,status,inputs[:2]+outputs)
            return dict(name=name,core_status=status,returncode=0,abi_status=0,
                        stdout_sha256=sha(response),stderr_sha256=sha(b""))
        need(nr==observation(private["image_sha256"]),"private process "+name)
        if name in {"launch","signature_mismatch"}:
            image=candidate["artifact_sha256"]
            official.append(dict(**observation(image),status="returned",runner_sha256=parent.RUNNER,
                         runner_source_unchanged=True,termination_confirmed=True,leader_termination_confirmed=True,
                         execution_started=True,artifact_sha256=image,core_sha256=CORE))
    need(upper["records"]==official and len(official)==2 and len(expected)==31 and len(cores)==13 and
         cores["launch"]==cores["declared_two_actual_one"]!=cores["body_31"],"corpus coverage")
    cap,partition,diff=map(read,("capacity","partition","differential"))
    sections=partition["sections"]
    need(cap["raw"]==cap["reachable"] and cap["caps"]["nodes"]==262144 and
         partition["over_limit_sha256"]==cap["exact_reuse"]["sha256"] and
         sum(p["real_bodies"] for p in sections)==cap["exact_reuse"]["functions"]==310 and
         sum(p["crossing_calls"] for p in sections)==896 and not partition["production_verified_program_issued"]
         and not partition["full_single_document_admitted"] and len(partition["controls"])==5,"partition")
    for model in (cap["raw"],cap["exact_reuse"]):
        need(model["verdict"]=={"dict":"E_HIA_LIMIT","wire":"E_HIA_LIMIT"} and
             model["nodes"]==262144+model["over"]>262144,"limit")
    need(build["nodes"]+build["remaining"]==262144 and build["remaining"]==15005 and
         build["functions"]==218 and build["admission_functions"]==76,"compact")
    need(diff["compact_program"]==CORE and diff["generic_program"]==cap["closure"]["owner_cores"][0] and
         [(r["generic_status"],r["compact_status"]) for r in diff["rows"]]==[(0,0)]*3+[(33,33),(0,0),(0,31)]
         and diff["rows"][-2]["host_refusal"]=="E_HIA_SSA" and
         len({tuple(r["inputs"]) for r in diff["rows"]})==6,"held-out observations")
    proof,text=map(read,("proof","portable"))
    need(proof["core"]==text["whole_core"]==text["composed_core"]==CORE and
         text["source"]["refusal"]=="E_HIA_ASSEMBLY_LIMIT" and
         text["source"]["lines"]>text["limits"]["lines"] and text["individually_authorized"] is False and
         text["canonical_bytes"]==build["bytes"] and
         sum(p["functions"] for p in text["fragments"].values())==218 and
         all(p["lines"]<=text["limits"]["lines"] for p in text["fragments"].values()),"assembly limits")
    need(len(proof["queries"])==6 and "original" in proof["queries"] and proof["normal_returns_only"] is True and
         proof["callee_correctness_proven"] is False and proof["backend_refinement_proven"] is False and
         all(v["z3"]==v["cvc5"]==("unsat" if k=="original" else "sat") and
             (v["witness"] is None)==(k=="original") and v["paths"]==6 and
             v["smt2"].startswith("(set-logic QF_BV)") and v["smt2"].endswith("(check-sat)\n")
             for k,v in proof["queries"].items()),"gate query report")
    return dict(schema="hia.offline-unified-evidence.v1",program=CORE,checkout=parent.CHECKOUT["head"],
                entry=ENTRY,isolated=len(expected),official=len(official),vm=len(vm["records"]),peaks=peaks,
                status=Counter(str(s) for _,_,s,_ in expected),independent_reconstructions=len(cores),
                events=Counter(str(len(r["events"])) for r in vm["records"]),distinct_core_payloads=len(set(cores.values())),
                differential=len(diff["rows"]),controller_text=private["identical_code"][".text"]["length"],
                generated_target_invoked=False,live_reexecution=False)


if __name__=="__main__":
    sys.stdout.buffer.write(pretty(run(cli(False).parse_args())))
