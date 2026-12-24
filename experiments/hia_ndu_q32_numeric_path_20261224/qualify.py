"""Actual original numeric Q32 path, direct HIA ABI, existing VM, Rust oracle."""
from __future__ import annotations
from pathlib import Path
from hashlib import sha256
import argparse
import json
import random
import struct
import subprocess
import sys
import time
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine,compile_program_machine
from hepta.hia_agent_runner import run_native_batch,run_reference_batch
from hepta.hia_agent_buffers import PROFILE as ABI_PROFILE,buffer_observation
Q=1<<32;L=1_000_000*Q
MANIFEST=(("q32_numeric_path",16384),)
STATUS={1:"Horizon",2:"InvalidBounds",3:"InvalidDiscount",4:"projected utility is unsupported by this bridge profile",5:"extent"}

def require(ok,why):
    if not ok:raise RuntimeError(why)
def digest(x):return sha256(x.encode()).hexdigest()
def pack(values):return b"".join(struct.pack("<q",x) for x in values)
def path_oracle(terminal,events):
    """Unbounded signed integer product, independently implement original ties-even."""
    if not 1<=len(events)<=512:return 1,None
    if not -L<=terminal<=L:return 2,None
    for instant,discount in events:
        if not 0<=discount<=Q:return 3,None
        if not -L<=instant<=L:return 2,None
    values=[None]*(len(events)+1);values[-1]=terminal;projected=0
    for j in range(len(events)-1,-1,-1):
        instant,discount=events[j]
        product=discount*values[j+1];mag=abs(product)
        quotient,remainder=divmod(mag,Q)
        if 2*remainder>Q or 2*remainder==Q and quotient%2:quotient+=1
        signed=-quotient if product<0 else quotient
        raw=instant+signed
        value=max(-L,min(L,raw))
        projected+=int(raw!=value)
        values[j]=value
    return (4,None) if projected else (0,values)
def original_request(identifier,terminal,events,verified=True):
    def event(j,instant,discount):
        return {"event_digest":digest(f"{identifier}:{j}"),"preference_digest":digest("q32-exact-original-numeric-oracle"),
                "instant_q32":instant,"discount_q32":discount}
    def candidate(name,ver,term,steps):
        return {"id":name,"verified":ver,"verification_digest":digest(identifier+":"+name+":verify"),
                "support_digest":digest(identifier+":"+name+":support"),"events":steps,"terminal_q32":term,
                "resource_cost_q32":0,"risk_q32":0,"uncertainty_q32":0}
    return {"schema":"hepta.hia.ndu.request.v1","objective_digest":digest("finite numeric Q32 path"),
            "snapshot_digest":digest(identifier+":snapshot"),"generation":1,
            "utility_unit":"q32","resource_unit":"modeled-work","risk_unit":"probability",
            "risk_ceiling_q32":Q,"resource_budget_q32":0,"candidates":[
                candidate("abstain",True,0,[event("abstain",0,Q)]),
                candidate("candidate",verified,terminal,[event(j,x,d) for j,(x,d) in enumerate(events)])]}
def cases():
    result=[]
    def add(name,term,events,verified=True):result.append((name,term,events,verified))
    for term in (0,1,2,3,4,-1,-2,-3,-4,Q,-Q,L,-L,L-1,-L+1):
        for d in (0,1,Q//2-1,Q//2,Q//2+1,Q-1,Q):
            add(f"tie-{term}-{d}",term,[(0,d)])
    # Exact SAT half-up counterexample and sign/parity companions from
    # the independent arithmetic lemma (also actual Rust comparisons).
    for term in (Q//2,-Q//2,3*Q//2,-3*Q//2):
        add("literal-half-up-witness-"+str(term),term,[(0,1)])
    add("positive-projection",L,[(L,Q)])
    add("negative-projection",-L,[(-L,Q)])
    add("invalid-terminal-pos",L+1,[(0,0)])
    add("invalid-terminal-neg",-L-1,[(0,0)])
    add("invalid-discount-negative",0,[(0,-1)])
    add("invalid-discount-large",0,[(0,Q+1)])
    add("invalid-instant",0,[(L+1,0)])
    add("invalid-discount-precedence",0,[(L+1,-1)])
    add("empty-horizon",0,[])
    add("horizon-513",0,[(0,0)]*513)
    add("horizon-512",0,[((i%19-9)*Q,Q//2+(i%3)-1) for i in range(512)])
    add("horizon-511",1,[(1 if i%2 else -1,Q//2) for i in range(511)])
    add("late-numeric-refusal",0,[(L,Q),(0,Q+1)])
    add("unverified-high-value",100*Q,[(100*Q,Q)],False)
    rng=random.Random(20261224)
    for i in range(60):
        n=rng.randrange(2,13)
        term=rng.randrange(-L//8,L//8)
        events=[(rng.randrange(-L//8,L//8),rng.randrange(0,Q+1)) for _ in range(n)]
        add("seeded-"+str(i),term,events)
    return result
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--oracle-hepta-root",type=Path,required=True);p.add_argument("--identity",type=Path,required=True)
    p.add_argument("--output",required=True,type=Path);a=p.parse_args()
    out=a.output.resolve();out.mkdir(exist_ok=False,parents=True)
    report={"schema":"hepta.hia.experimental.ndu-q32-numeric-path.v1","status":"failed","authority":"DENY_ALL",
            "scope":"actual standard HIA v9 reverse recursion numeric path for original fixed bridge bounds; digest/event identity/candidate decision not rewritten",
            "source_head":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()}
    def save(n,o):(out/n).write_text(json.dumps(o,indent=2,sort_keys=True)+"\n")
    started=time.monotonic_ns()
    try:
        source=Path(__file__).with_name("q32_path.hepta").read_bytes()
        program=assemble_program(source)
        report.update(source_sha256=sha256(source).hexdigest(),core_sha256=program.sha256)
        image=emit_program_machine(program,foreign_buffer_exports=MANIFEST)
        default=emit_program_machine(program)
        require("q32_numeric_path" not in default.exports,"ordinary native defaults exposed borrowed path")
        require("q32_numeric_path" in image.exports and image.foreign_buffer_exports==MANIFEST,"exact explicit ABI binding")
        (out/"path.o").write_bytes(image.object_bytes)
        library=out/"path.so"
        build=compile_program_machine(image,program=program,output=library,kind="shared",linker="ld")
        data=library.read_bytes()
        report.update(object_sha256=image.sha256,linked_sha256=sha256(data).hexdigest(),actual_exports=list(image.exports),default_exports=list(default.exports),abi="explicit borrowed-byte snapshot")
        save("build.json",build)
        metadata=[]; native_cases=[]; expectations=[]; oracle_cases=[]
        for name,terminal,events,verified in cases():
            status,vals=path_oracle(terminal,events)
            raw=struct.pack("<Qq",len(events),terminal)+pack([x for event in events for x in event])
            initial=b"\xa5"*(8*(len(events)+1))
            expected=initial if status else pack(vals)
            metadata.append({"id":name,"horizon":len(events),"expected_status":status,"expected_values":vals,"verified_caller":verified})
            oracle_cases.append({"id":name,"request":original_request(name,terminal,events,verified)})
            obs={"status":"returned","values":[status],"buffers":[buffer_observation(0,"readbuf",raw),buffer_observation(1,"mutbuf",expected)]}
            native_cases.append({"function":"q32_numeric_path","arguments":[{"bytes_hex":raw.hex()},{"bytes_hex":initial.hex()}],"expected":obs})
            expectations.append(expected)
        for name,raw,length in (("extent-short-header",b"\0"*8,8),("extent-short-events",struct.pack("<Qq",1,0),16),
                               ("extent-bad-output",struct.pack("<Qq",1,0)+pack([0,Q]),17),
                               ("extent-extra-input",struct.pack("<Qq",1,0)+pack([0,Q])+b"\0",16)):
            initial=b"\xa5"*length
            metadata.append({"id":name,"horizon":None,"expected_status":5,"expected_values":None,"verified_caller":None})
            obs={"status":"returned","values":[5],"buffers":[buffer_observation(0,"readbuf",raw),buffer_observation(1,"mutbuf",initial)]}
            native_cases.append({"function":"q32_numeric_path","arguments":[{"bytes_hex":raw.hex()},{"bytes_hex":initial.hex()}],"expected":obs})
            expectations.append(initial)
        save("cases.json",metadata);save("native-cases.json",native_cases);save("original-requests.json",oracle_cases)
        # Use actual pinned corrected Rust provider from its separately verified
        # source checkout and exact native receipt. No replacement evaluator.
        subprocess.run([sys.executable,"-B",str(Path(__file__).with_name("original_oracle.py")),
            "--oracle-hepta-root",str(a.oracle_hepta_root.resolve()),"--identity",str(a.identity.resolve()),
            "--cases",str(out/"original-requests.json"),"--output",str(out/"original-responses.json")],check=True,timeout=120)
        oracle=json.loads((out/"original-responses.json").read_bytes())
        require(len(oracle["rows"])==len(oracle_cases),"original oracle result extent")
        for r,case in zip(oracle["rows"],metadata):
            require(r["id"]==case["id"],"original oracle order")
            status=case["expected_status"]
            if status:
                require(r["status"]=="refused" and STATUS[status] in r["error"],("original refusal differs",case,r))
            else:
                require(r["status"]=="returned" and r["values"]==case["expected_values"] and r["projection_count"]==0 and
                        r["authority"]=="DENY_ALL" and r["safety_certificate"] is False,("original numeric values differ",case,r))
                if not case["verified_caller"]:
                    require(r["advisory_candidate_id"]=="abstain","native Rust decision hard gate changed")
        signatures={"q32_numeric_path":{"params":["readbuf","mutbuf"],"returns":["u32"],"abi":ABI_PROFILE,"max_buffer_bytes":16384}}
        # Bounded original owned runners; complete post-exit native snapshots,
        # no arbitrary host pointer or native output supplied by the caller.
        vm=run_reference_batch(program,native_cases,timeout_ms=60000,memory_bytes=512*1024*1024,foreign_buffer_exports=MANIFEST)
        native=run_native_batch(data,signatures,native_cases,timeout_ms=60000,memory_bytes=512*1024*1024,
            warmup=0,repetitions=1,foreign_buffer_exports=MANIFEST)
        save("vm-observations.json",vm);save("native-observations.json",native)
        for arm,observed in (("reference",vm),("native",native)):
            require(observed["status"]=="returned" and observed["termination_confirmed"] and observed["report"]["complete"],(arm,"incomplete actual runner",observed["status"]))
            require(len(observed["report"]["observations"])==len(native_cases),arm+" observation extent")
            for index,(row,case) in enumerate(zip(observed["report"]["observations"],native_cases)):
                require({k:row[k] for k in ("status","values","buffers")}==case["expected"] and not row.get("mismatch",False),
                        (arm,index,metadata[index],row))
        # Single-case capture of the actual mapped output vector proves the
        # full 513 values directly, not only digest comparison.
        at=next(i for i,r in enumerate(metadata) if r["id"]=="horizon-512")
        captured=run_native_batch(data,signatures,[native_cases[at]],timeout_ms=15000,memory_bytes=512*1024*1024,
                                 foreign_buffer_exports=MANIFEST,capture_buffers=True)
        require(captured["status"]=="returned" and captured["termination_confirmed"],"maximum-horizon capture incomplete")
        buffer=next(x for x in captured["captured_buffers"] if x["argument"]==1)["data"]
        require(buffer==expectations[at] and list(struct.unpack("<"+"q"*(len(buffer)//8),buffer))==oracle["rows"][at]["values"],"actual raw horizon 512 vector differs")
        (out/"horizon-512-native-output.bin").write_bytes(buffer)
        raw_refusals=[]
        for identifier in ("positive-projection","invalid-discount-precedence","extent-bad-output"):
            index=next(i for i,x in enumerate(metadata) if x["id"]==identifier)
            capture=run_native_batch(data,signatures,[native_cases[index]],timeout_ms=15000,memory_bytes=512*1024*1024,
                                     foreign_buffer_exports=MANIFEST,capture_buffers=True)
            require(capture["status"]=="returned" and capture["termination_confirmed"],"raw refusal capture incomplete")
            actual=next(x for x in capture["captured_buffers"] if x["argument"]==1)["data"]
            require(actual==expectations[index] and all(x==0xa5 for x in actual),("raw refusal changed output",identifier))
            raw_refusals.append({"id":identifier,"complete_output_bytes":len(actual),"sha256":sha256(actual).hexdigest()})
        report["raw_refusal_no_write_captures"]=raw_refusals
        report["additional_actual_capture_calls"]=4
        report.update(status="completed",native_case_count=len(native_cases),rust_oracle_cases=len(oracle_cases),
            vm_passed_cases=len(native_cases),native_passed_cases=len(native_cases),original_rust_oracle_passed_cases=len(oracle_cases),
            numeric_refusal_counts={str(k):sum(x["expected_status"]==k for x in metadata) for k in range(6)},
            max_horizon_raw_values=len(buffer)//8,max_horizon_output_sha256=sha256(buffer).hexdigest(),
            native_measured_calls=native["report"]["measured_calls"],native_call_total_ns=native["report"]["total_native_ns"],
            original_identity=oracle["original_identity"],original_binary_sha256=oracle["binary_sha256"],original_build_receipt_sha256=oracle["build_receipt_sha256"],
            original_candidate_decision_not_rewritten=True,all_actual_expected_buffer_snapshots_equal=True)
    except BaseException as e:
        report["failure"]=str(e);raise
    finally:
        report["wall_ns"]=time.monotonic_ns()-started;save("report.json",report)
    print(json.dumps(report,indent=2,sort_keys=True))
if __name__=="__main__":main()
