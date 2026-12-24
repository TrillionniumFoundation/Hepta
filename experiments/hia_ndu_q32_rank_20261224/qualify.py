"""Finite actual standard HIA v9 Q32 rank, fed by actual native Q32 path output."""
from pathlib import Path
import argparse, ctypes, hashlib, json, random, struct, subprocess, sys, time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine,compile_program_machine,HIAProgramNativeRejected
from hepta.hia_agent_runner import run_native_batch,run_reference_batch,_sealed_native_functions
from hepta.hia_agent_buffers import PROFILE,buffer_observation
Q=1<<32; L=1_000_000*Q; M=(1<<64)-1; S=(1<<63)-1
REASONS=("HardConstraintViolation","RiskCeilingExceeded","ResourceCeilingExceeded")
DISPOSITIONS=("InfeasibleExplicitAbstain","UniqueParetoRecommendation","ParetoSetRequiresSlowPath")
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def dg(s):return sha(s.encode())
def pack(*nums):return b"".join(struct.pack("<Q",x&M) for x in nums)
def candidate(case,name,val=0,verified=True,risk=0,cost=0,unc=0,events=None):
    if events is None:events=[(val,Q)]
    return {"id":name,"verified":verified,"verification_digest":dg(case+name+"v"),"support_digest":dg(case+name+"s"),
            "terminal_q32":0,"events":[{"event_digest":dg(case+name+str(j)),"preference_digest":dg("rank-test"),
              "instant_q32":v,"discount_q32":d} for j,(v,d) in enumerate(events)],"resource_cost_q32":cost,"risk_q32":risk,"uncertainty_q32":unc}
def cases():
    rows=[]
    def add(name,cs,cap=1,budget=1,abstain=None,error=None,status=None):
        a=candidate(name,"abstain") if abstain is None else abstain
        # Deliberately alternate input ordering; explicit ordinal input canonicalizes independently.
        all_cs=([a]+cs)[::-1] if len(rows)%2 else cs+[a]
        rows.append({"id":name,"error":error,"rank_status":status,"request":{
          "schema":"hepta.hia.ndu.request.v1","objective_digest":dg("finite original rank"),"snapshot_digest":dg(name+"snapshot"),
          "generation":1,"utility_unit":"q32","resource_unit":"modeled-work","risk_unit":"probability",
          "risk_ceiling_q32":cap,"resource_budget_q32":budget,"candidates":all_cs}})
    add("only-abstain",[])
    add("negative",[candidate("negative","negative",-Q)])
    add("zero-tie",[candidate("zero-tie","zero",0)])
    add("positive-tie",[candidate("positive-tie","z",3,unc=Q),candidate("positive-tie","a",3),candidate("positive-tie","middle",2)])
    add("all-reasons",[candidate("all-reasons",f"m{mask}",100+mask,not(mask&1),2 if mask&2 else 1,2 if mask&4 else 1) for mask in range(1,8)])
    add("all-reasons-with-valid",[candidate("all-reasons-with-valid",f"m{mask}",100+mask,not(mask&1),2 if mask&2 else 1,2 if mask&4 else 1) for mask in range(8)])
    add("boundary",[candidate("boundary","a",1,risk=Q,cost=S,unc=Q),candidate("boundary","b",2,risk=Q,cost=S,unc=0)],Q,S)
    add("zero-cap",[candidate("zero-cap","below",1),candidate("zero-cap","risk",2,risk=1),candidate("zero-cap","resource",3,cost=1)],0,0)
    add("sorted-ordinal",[candidate("sorted-ordinal","a",1),candidate("sorted-ordinal","z",2),candidate("sorted-ordinal","aa",2)])
    add("max-count",[candidate("max-count",f"c{i:03}",i%9-4,True,i%2,i%2,i%3) for i in range(127)])
    rng=random.Random(20261224)
    for i in range(16):
        name=f"random-{i}";cs=[]
        for j in range(3+i%5):
            cs.append(candidate(name,f"c{j}",verified=bool(rng.randrange(2)),risk=rng.randrange(5),cost=rng.randrange(5),
             unc=rng.randrange(Q+1),events=[(rng.randrange(-Q,Q),rng.randrange(Q+1)) for k in range(1+i%4)]))
        add(name,cs,2,2)
    for name,kwargs in (("bad-abstain-value",{"val":1}),("bad-abstain-hard",{"verified":False}),
                        ("bad-abstain-risk",{"risk":1}),("bad-abstain-resource",{"cost":1}),("bad-abstain-unc",{"unc":1})):
        add(name,[candidate(name,"a",1)],abstain=candidate(name,"abstain",**kwargs),error="abstain must be",status=3)
    for name,kwargs in (("bad-risk",{"risk":Q+1}),("bad-cost",{"cost":-1}),("bad-unc",{"unc":Q+1})):
        add(name,[candidate(name,"z",1,**kwargs)],error="invalid candidate cost, risk or uncertainty",status=2)
    add("invalid-cap",[candidate("invalid-cap","a",1)],cap=Q+1,error="invalid budget, risk ceiling or units",status=1)
    add("invalid-budget",[candidate("invalid-budget","a",1)],budget=-1,error="invalid budget, risk ceiling or units",status=1)
    # Zero final numerical value alone cannot attest zero effect across the path.
    add("abstain-cancelled-effects",[candidate("abstain-cancelled-effects","a",1)],
        abstain=candidate("abstain-cancelled-effects","abstain",events=[(1,Q),(-1,Q)]),
        error="abstain must be",status=None)
    return rows
def build(path,name,out):
    src=path.read_bytes();p=assemble_program(src);manifest=((name,16384),) if name!="q32_rank" else (("q32_abstain_path",16384),(name,16384))
    try:default=emit_program_machine(p)
    except HIAProgramNativeRejected as e:
        require(name=="q32_rank" and "between 1 and 128 admitted entrypoints" in str(e),"unexpected default refusal")
    else:require(name not in default.exports,"ordinary profile leaked rank/path")
    o=emit_program_machine(p,foreign_buffer_exports=manifest)
    require(name in o.exports and o.foreign_buffer_exports==manifest,"explicit ABI lost")
    (out/(name+".o")).write_bytes(o.object_bytes)
    lib=out/(name+".so")
    compile_program_machine(o,program=p,output=lib,kind="shared",linker="ld")
    data=lib.read_bytes()
    sigs={name:{"params":["readbuf","mutbuf"],"returns":["u32"],"abi":PROFILE,"max_buffer_bytes":16384}}
    if name=="q32_rank":sigs["q32_abstain_path"]={"params":["readbuf"],"returns":["u32"],"abi":PROFILE,"max_buffer_bytes":16384}
    return p,data,manifest,sigs,{
       "source_sha256":sha(src),"core_sha256":p.sha256,"object_sha256":o.sha256,"linked_sha256":sha(data)}
def owned_call(fn,raw,initial):
    # One test-only process; separate live byte allocations with two guards.
    guard=b"\xC7"*32
    inp=ctypes.create_string_buffer(guard+raw+guard,len(raw)+64)
    dst=ctypes.create_string_buffer(guard+initial+guard,len(initial)+64)
    output=int(fn(ctypes.addressof(inp)+32,len(raw),ctypes.addressof(dst)+32,len(initial)))
    require(output>>32==0,"unexpected ABI refusal")
    require(inp.raw==guard+raw+guard and dst.raw[:32]==guard and dst.raw[-32:]==guard,"owner bytes/canaries changed")
    return output&0xffffffff,dst.raw[32:-32]
def owned_read_call(fn,raw):
    guard=b"\xc7"*32
    b=ctypes.create_string_buffer(guard+raw+guard,len(raw)+64)
    result=int(fn(ctypes.addressof(b)+32,len(raw)))
    require(result>>32==0 and b.raw==guard+raw+guard,"read-only owned guard altered bytes or refused ABI")
    return result&0xffffffff
def guard_case(raw,status):
    return {"function":"q32_abstain_path","arguments":[{"bytes_hex":raw.hex()}],
            "expected":{"status":"returned","values":[status],"buffers":[buffer_observation(0,"readbuf",raw)]}}
def path_input(c):
    return pack(len(c["events"]),c["terminal_q32"],*[x for e in c["events"] for x in (e["instant_q32"],e["discount_q32"])])
def projection_to_rank(response,ids):
    # This is only independent test-side serialization of the original Rust result.
    evaluated=response["evaluated_candidate_ids"];front=response["pareto_candidate_ids"];selected=response["advisory_candidate_id"]
    reasons={r["id"]:sum(1<<REASONS.index(x) for x in r["reasons"]) for r in response["rejected"]}
    require(set(evaluated)|set(reasons)==set(ids),"actual original coverage")
    return pack(DISPOSITIONS.index(response["disposition"]),ids.index(selected) if selected is not None else M,
       len(evaluated),len(front),*[x for name in ids for x in (reasons.get(name,0),int(name in front))])
def case_record(raw,initial,status,expected):
    return {"function":"q32_rank","arguments":[{"bytes_hex":raw.hex()},{"bytes_hex":initial.hex()}],
      "expected":{"status":"returned","values":[status],"buffers":[buffer_observation(0,"readbuf",raw),buffer_observation(1,"mutbuf",expected)]}}
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("oracle-hepta-root","identity","output"):ap.add_argument("--"+name,type=Path,required=True)
    a=ap.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    def save(name,data):(out/name).write_text(json.dumps(data,indent=2,sort_keys=True)+"\n")
    began=time.monotonic_ns()
    rows=cases();save("original-requests.json",rows)
    subprocess.run([sys.executable,"-B",str(Path(__file__).with_name("original_oracle.py")),
        "--oracle-hepta-root",str(a.oracle_hepta_root.resolve()),"--identity",str(a.identity.resolve()),"--cases",
        str(out/"original-requests.json"),"--output",str(out/"original-responses.json")],check=True,timeout=120)
    oracle=json.loads((out/"original-responses.json").read_bytes())
    rank,data,manifest,sigs,identity=build(Path(__file__).with_name("q32_rank.hepta"),"q32_rank",out)
    _path,path_data,_pm,path_sigs,path_identity=build(Path(__file__).parent.parent/"hia_ndu_q32_numeric_path_20261224/q32_path.hepta","q32_numeric_path",out)
    controls=[];guard_controls=[];observations=[];path_calls=0;original_accept=0;original_refuse=0;rank_refuse=0;out_of_scope=[]
    with _sealed_native_functions(path_data,path_sigs) as native_path, _sealed_native_functions(data,sigs) as native_rank:
        for item,actual in zip(rows,oracle["rows"],strict=True):
            require(item["id"]==actual["id"],"original response ordering")
            req=item["request"];candidates=sorted(req["candidates"],key=lambda c:c["id"]);ids=[c["id"] for c in candidates]
            abstain=next(c for c in candidates if c["id"]=="abstain")
            ab_raw=path_input(abstain)
            ab_status=2 if item["id"] in ("bad-abstain-value","abstain-cancelled-effects") else 0
            require(owned_read_call(native_rank["q32_abstain_path"],ab_raw)==ab_status,(item["id"],"actual zero-effect guard"))
            guard_controls.append(guard_case(ab_raw,ab_status))
            if item["error"]:
                require(actual["status"]=="refused" and item["error"] in actual["error"],(item["id"],actual))
                original_refuse+=1
                if item["rank_status"] is None:
                    out_of_scope.append(item["id"]);require(ab_status==2,"history guard failed to stop canceled effects");continue
            else:
                require(actual["status"]=="returned",(item["id"],actual))
                response=actual["response"]
                require(response["authority"]=="DENY_ALL" and response["safety_certificate"] is False,"upstream authority")
                original_accept+=1
            values=[]
            # Actual physical native path result, not host-computed numerical utility.
            for c in candidates:
                raw=path_input(c)
                status,b=owned_call(native_path["q32_numeric_path"],raw,b"\xa5"*8*(len(c["events"])+1))
                path_calls+=1;require(status==0,(item["id"],c["id"],status))
                if not item["error"]:
                    expected_path=next(x for x in response["paths"] if x["id"]==c["id"])
                    require(b==pack(*expected_path["values_q32"]),"original numeric path bytes differ")
                values.append(struct.unpack_from("<q",b)[0])
            raw=pack(len(ids),ids.index("abstain"),req["risk_ceiling_q32"],req["resource_budget_q32"],
                     *[x for c,v in zip(candidates,values) for x in (v,int(c["verified"]),c["risk_q32"],c["resource_cost_q32"],c["uncertainty_q32"])])
            initial=b"\xa5"*(32+16*len(ids))
            status=item["rank_status"] or 0
            expected=initial if status else projection_to_rank(response,ids)
            actual_status,actual_bytes=owned_call(native_rank["q32_rank"],raw,initial)
            require((actual_status,actual_bytes)==(status,expected),(item["id"],actual_status,actual_bytes.hex(),expected.hex()))
            controls.append(case_record(raw,initial,status,expected))
            observations.append({"id":item["id"],"candidate_order":ids,"actual_numeric_values":values,"native_status":actual_status,
                                 "native_output_hex":actual_bytes.hex(),"original_disposition":None if status else response["disposition"]})
            rank_refuse+=bool(status)
        valid=pack(1,0,Q,0,0,1,0,0,0)
        for name,raw,size,status in (("short-header",b"\0"*31,48,4),("extra-input",valid+b"\0",48,4),
          ("short-output",valid,47,4),("over-output",valid,49,4),("zero-count",pack(0,0,Q,0),32,1),
          ("too-many",pack(129,0,Q,0),48,1),("index-out",pack(1,1,Q,0)+valid[32:],48,1),
          ("bad-verified",pack(1,0,Q,0,0,2,0,0,0),48,2),("bad-utility",pack(1,0,Q,0,L+1,1,0,0,0),48,2),
          ("late-domain",pack(3,0,Q,0,0,1,0,0,0,1,1,0,0,0,0,1,0,0,Q+1),80,2),
          ("late-abstain",pack(3,2,Q,0,1,1,0,0,0,1,1,0,0,0,0,0,0,0,0),80,3)):
            initial=b"\xa5"*size
            require(owned_call(native_rank["q32_rank"],raw,initial)==(status,initial),("native no write",name))
            controls.append(case_record(raw,initial,status,initial));observations.append({"id":name,"native_status":status,"native_output_hex":initial.hex()})
            rank_refuse+=1
        for raw,status in ((pack(0,0),1),(pack(513,0),1),(pack(1,0,0),1),(pack(1,1,0,Q),2),
                           (pack(2,0,0,Q,-1,Q),2),(pack(512,0,*([0,Q]*512)),0)):
            require(owned_read_call(native_rank["q32_abstain_path"],raw)==status,"native zero-effect guard control")
            guard_controls.append(guard_case(raw,status))
    save("actual-native-owned-observations.json",observations);save("vm-and-native-cases.json",controls+guard_controls)
    vm=run_reference_batch(rank,controls+guard_controls,timeout_ms=60000,memory_bytes=512*1024*1024,foreign_buffer_exports=manifest)
    nr=run_native_batch(data,sigs,controls+guard_controls,timeout_ms=60000,memory_bytes=512*1024*1024,foreign_buffer_exports=manifest)
    for arm,obs in (("reference",vm),("native",nr)):
        require(obs["status"]=="returned" and obs["termination_confirmed"] and obs["report"]["complete"],(arm,obs["status"]))
        for c,actual in zip(controls+guard_controls,obs["report"]["observations"],strict=True):
            require(not actual.get("mismatch",False) and {k:actual[k] for k in c["expected"]}==c["expected"],(arm,actual,c))
        save(arm+"-observations.json",obs)
    report={"schema":"hepta.hia.experimental.ndu-q32-rank.v1","status":"completed","authority":"DENY_ALL",
       "scope":"ordered ordinal one-organ utility policy after numeric path admission; separate actual zero-effect path guard; no identities/digests/agent adoption",
       "rank":identity,"numeric_path":path_identity,"actual_native_path_calls":path_calls,"original_accepted":original_accept,
       "original_refused":original_refuse,"separate_history_guard_original_refusals":out_of_scope,"actual_readonly_abstain_guard_calls":len(guard_controls),
       "actual_guarded_rank_calls":len(controls),"actual_rank_no_write_refusals":rank_refuse,"vm_passed":len(controls+guard_controls),
       "disposable_native_passed":len(controls+guard_controls),"all_reason_masks":list(range(8)),"maximum_candidate_count":128,
       "original_identity":oracle["original_identity"],"original_binary_sha256":oracle["binary_sha256"],
       "original_build_receipt_sha256":oracle["build_receipt_sha256"],"wall_ns":time.monotonic_ns()-began}
    save("report.json",report);print(json.dumps(report,indent=2,sort_keys=True))
if __name__=="__main__":main()
