"""Original corrected Rust raw requests versus one actual HIA-owned evaluation-v2 call."""
from pathlib import Path
import argparse,ctypes,hashlib,importlib.util,json,struct,subprocess,sys,time
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
sp=importlib.util.spec_from_file_location("previous_receipt_owner",HERE.parent/"hia_ndu_q32_native_receipt_owner_20261224/qualify.py");q=importlib.util.module_from_spec(sp);sp.loader.exec_module(q)
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine,compile_program_machine
from hepta.hia_agent_runner import _sealed_native_functions,run_native_batch,run_reference_batch
from hepta.hia_agent_buffers import PROFILE,buffer_observation
NAMES={q.q.own.P128:"evaluation_owner_128k",q.q.own.P1M:"evaluation_owner_1m"}
MANIFEST=tuple((n,1<<20) for n in sorted(NAMES.values()));BUDGET=450000;OUT=117272
def require(x,msg):q.require(x,msg)
def sigs():return {n:{"params":q.q.TYPES,"returns":["u32"],"abi":PROFILE,"max_buffer_bytes":1<<20} for n in NAMES.values()}
def h(raw):return hashlib.sha256(raw).digest()
def expected(wire,response):
    previous=q.expected(wire,response);req=json.loads(wire);ev=q.q.own.ev;rank=q.q.own.rank
    obj=bytes.fromhex(req["objective_digest"]);snapshot=bytes.fromhex(req["snapshot_digest"]);request=h(wire)
    units=h(ev.units(req));axis=h(b"utility.net/risk.tail/resource.optimization.v1")
    policy=h(ev.expected_policy());profile=h(ev.expected_profile(req,axis,units))
    require(profile.hex()==response["utility_profile_digest"] and policy.hex()==response["evaluation_policy_digest"],"original profile/policy hashes")
    by={x["id"]:x for x in req["candidates"]};paths={x["id"]:x for x in response["paths"]};supports={}
    for cid in sorted(by):
        c=by[cid];v=paths[cid]["values_q32"][0]
        bound=h(b"hia.ndu.compiler-candidate.v1\0"+request+snapshot+bytes.fromhex(c["verification_digest"])+bytes.fromhex(c["support_digest"])+bytes.fromhex(paths[cid]["recursive_evidence_digest"]))
        contrib=b"hepta.ndu.contribution.v1"+ev.idb(cid)+ev.idb("hia.compiler")+obj+ev.be(req["generation"])+bytes([int(not c["verified"])])+ev.axes(c,v)+bound
        supports[cid]=h(h(contrib))
    def candidate(cid):return ev.idb(cid)+ev.axes(by[cid],paths[cid]["values_q32"][0])+supports[cid]+b"\0"
    selected=response["advisory_candidate_id"];disp=rank.DISPOSITIONS.index(response["disposition"])
    body=b"hepta.ndu.evaluation.v1"+obj+profile+b"\0"+ev.be(req["generation"])+bytes([disp])+ev.p32(len(response["evaluated_candidate_ids"]))+b"".join(candidate(cid) for cid in response["evaluated_candidate_ids"])+ev.p32(len(response["rejected"]))+b"".join(ev.idb(x["id"])+ev.p32(len(x["reasons"]))+bytes(rank.REASONS.index(y) for y in x["reasons"]) for x in response["rejected"])+ev.p32(len(response["pareto_candidate_ids"]))+b"".join(candidate(cid) for cid in response["pareto_candidate_ids"])+(b"\0" if selected is None else b"\1"+ev.idb(selected))
    base=h(body);final=h(b"hepta.ndu.evaluation.v2"+base+policy+bytes([disp]))
    require(final.hex()==response["evaluation_digest"],"independent complete original evaluation v2 oracle")
    return previous+profile+policy+base+final+b"".join(supports[x] for x in sorted(supports))
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("oracle-hepta-root","identity","cases","output"):ap.add_argument("--"+name,type=Path,required=True)
    a=ap.parse_args();out=a.output.resolve();out.mkdir(exist_ok=False,parents=True)
    def save(n,x):(out/n).write_text(json.dumps(x,indent=2,sort_keys=True)+"\n")
    start=time.monotonic_ns();rows=json.loads(a.cases.read_bytes())
    base=next(x for x in rows if x["id"]=="positive-tie")
    req=json.loads(bytes.fromhex(base["wire_hex"]));req["generation"]=(1<<64)-1
    rows.append({**base,"id":"evaluation-generation-u64-max","wire_hex":q.q.prev.canonical(req).hex()})
    save("original-raw-cases.json",rows)
    subprocess.run([sys.executable,"-B",str(HERE.parent/"hia_ndu_q32_wire_binding_20261224/original_raw_oracle.py"),"--oracle-hepta-root",str(a.oracle_hepta_root.resolve()),"--identity",str(a.identity.resolve()),"--cases",str(out/"original-raw-cases.json"),"--output",str(out/"original-raw-responses.json")],check=True,timeout=120)
    original=json.loads((out/"original-raw-responses.json").read_bytes())
    p=assemble_program((HERE/"q32_evaluation_owner.hepta").read_bytes());img=emit_program_machine(p,foreign_buffer_exports=MANIFEST)
    lib=out/"evaluation-owner.so";(out/"evaluation-owner.o").write_bytes(img.object_bytes);compile_program_machine(img,program=p,output=lib,kind="shared",linker="ld");data=lib.read_bytes()
    native=0;good=0;refused=0;outside=0;abi_refused=0;digests=0;observations=[];controls=[];sample=None
    with _sealed_native_functions(data,sigs()) as f:
        for c,z in zip(rows,original["rows"],strict=True):
            require(c["id"]==z["id"],"exact original raw order")
            wire=bytes.fromhex(c["wire_hex"]);profile=c["profile"];decode=q.q.own.CAPS[profile][3];name=NAMES[profile];stage=c["expected"];init=b"\xa5"*OUT
            if stage=="over-foreign-cap":
                abi,code,b=q.q.call(f[name],wire,init,decode,BUDGET);native+=1
                require(z["status"]=="refused" and abi==1 and b==init,"actual foreign refusal")
                abi_refused+=1;observations.append({"id":c["id"],"original_error":z["error"],"native_abi":abi});continue
            if stage=="outside-profile":
                require(z["status"]=="returned","outside bounded only");want=q.q.own.SCOPE;exp=init;outside+=1
            elif z["status"]=="returned":
                require(stage=="accepted","unexpected original acceptance")
                payload=expected(wire,z["response"]);want=len(payload);exp=payload+init[want:];good+=1;digests+=len(z["response"]["paths"])
            else:
                require(z["status"]=="refused","genuine original refusal")
                if c["id"].startswith("measured_usage_"):
                    require(not c["id"].startswith("measured_usage_bounded_model_"),"bounded model refused")
                    want=4294967011 if "abstain must be" in z["error"] else 4294967010
                else:
                    require(stage!="accepted" and c["error"].lower() in z["error"].lower(),(c["id"],stage,z["error"]))
                    want=c.get("code")
                    if stage=="decoder" and want is None:want=0xffffffff
                    if stage=="numeric":want=4294966940+want
                    require(want is not None,"missing expected native status")
                exp=init;refused+=1
            abi,code,b=q.q.call(f[name],wire,init,decode,BUDGET);native+=1
            require(abi==0 and code==want and b==exp,(c["id"],abi,code,want,h(b).hex(),h(exp).hex()))
            ob={"id":c["id"],"profile":profile,"wire_bytes":len(wire),"actual_return":code,"original_status":z["status"],"exact_output":True}
            if z["status"]=="returned" and stage=="accepted":
                r=z["response"];ob.update(output_bytes=want,output_sha256=h(b[:want]).hex(),complete_native_rank_prefix_exact=True,all_native_event_receipt_digests_exact=True,actual_original_evaluation_v2=r["evaluation_digest"],actual_utility_profile_digest=r["utility_profile_digest"],actual_evaluation_policy_digest=r["evaluation_policy_digest"],actual_request_digest=r["request_digest"],candidate_receipt_count=len(r["paths"]),disposition=r["disposition"],advisory_candidate_id=r["advisory_candidate_id"],pareto_candidate_ids=r["pareto_candidate_ids"])
                if c["id"]=="positive-tie":sample=(name,wire,decode,b[:want])
            else:ob.update(no_write=True,original_error=z.get("error"),stage=stage)
            observations.append(ob)
            if c["id"] in ("only-abstain","positive-tie","event-digest-mutated","preference-digest-mutated","projection-before-later-candidate","missing-abstain") or c["id"].startswith("measured_usage_"):
                small=b"\xa5"*(want if want<=OUT else 240)
                controls.append(q.q.record(name,wire,small,decode,BUDGET,want,exp[:len(small)]))
        require(sample is not None,"actual tie sample")
        name,wire,decode,payload=sample
        for label,size,budget,db,want in (("short-output",len(payload)-1,BUDGET,decode,4294966903),("zero-output",0,BUDGET,decode,4294966903),("owner-budget-less",len(payload),BUDGET-1,decode,4294966904),("owner-budget-more",len(payload),BUDGET+1,decode,4294966904),("decoder-budget-zero",len(payload),BUDGET,0,q.q.own.BUDGET)):
            init=b"\xa5"*size;abi,code,b=q.q.call(f[name],wire,init,db,budget);native+=1
            require((abi,code,b)==(0,want,init),(label,abi,code,want));observations.append({"id":label,"actual_return":code,"no_write":True});controls.append(q.q.record(name,wire,init,db,budget,want,init))
    save("native-controls.json",controls)
    def batch(label,items,fn):
        completed=0;results=[]
        for i in range(0,len(items),4 if label=="native" else 1):
            segment=items[i:i+(4 if label=="native" else 1)];r=fn(segment);save(f"{label}-{i}.json",r)
            if r["status"]=="returned" and r["termination_confirmed"] and r["report"]["complete"]:
                for w,g in zip(segment,r["report"]["observations"],strict=True):
                    match=not g.get("mismatch",False) and {k:g.get(k) for k in w["expected"]}==w["expected"]
                    results.append({"control":i,"status":g["status"],"exact":match});completed+=match
                    if label=="native":require(match,(label,i,g["status"]))
            else:
                results.append({"control":i,"status":r["status"],"exact":False})
                if label=="native":raise RuntimeError((label,i,r["status"]))
        return completed,results
    nd,nrows=batch("native",controls,lambda x:run_native_batch(data,sigs(),x,timeout_ms=60000,memory_bytes=512<<20,foreign_buffer_exports=MANIFEST))
    vmcontrols=[controls[i] for i in (0,4,len(controls)-1)]
    vm,vrows=batch("vm",vmcontrols,lambda x:run_reference_batch(p,x,timeout_ms=60000,memory_bytes=512<<20,foreign_buffer_exports=MANIFEST))
    report={"schema":"hepta.hia.experimental.ndu-q32-native-evaluation-owner.v1","authority":"DENY_ALL","status":"completed","core_sha256":p.sha256,"object_sha256":img.sha256,"linked_sha256":h(data).hex(),"native_calls":native,"genuine_original_accepted_exact":good,"genuine_original_refused_exact":refused,"outside_bounded_only":outside,"actual_foreign_refused":abi_refused,"actual_original_candidate_receipt_digests":digests,"disposable_native":nd,"vm_exact":vm,"vm_controls":vrows,"original_identity":original["original_identity"],"original_binary_sha256":original["binary_sha256"],"original_build_receipt_sha256":original["build_receipt_sha256"],"observations":observations,"wall_ns":time.monotonic_ns()-start,"scope":"one Direct HIA-owned raw→rank→receipt→original evaluation-v2 native SHA; actual original Rust independent; no response wire, cold native module or runtime/adoption"}
    save("report.json",report);print(json.dumps(report,indent=2,sort_keys=True))
if __name__=="__main__":main()
