"""Actual one-organ original evaluation digest, fully native frame/SHA path."""
from pathlib import Path
import argparse,ctypes,hashlib,importlib.util,json,struct,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
def load_module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
rank_mod=load_module("previous_rank",HERE.parent/"hia_ndu_q32_rank_20261224/qualify.py")
receipt_mod=load_module("previous_receipt",HERE.parent/"hia_ndu_q32_receipt_20261224/qualify.py")
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine,compile_program_machine
from hepta.hia_agent_runner import run_native_batch,run_reference_batch,_sealed_native_functions
from hepta.hia_agent_buffers import PROFILE,buffer_observation
Q=1<<32;L=1_000_000*Q;M=(1<<64)-1;S=(1<<63)-1
def require(x,msg):
    if not x:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def p32(x):return struct.pack(">I",x)
def be(x):return int(x&M).to_bytes(8,"big")
def le(x):return int(x&M).to_bytes(8,"little")
def words(*x):return b"".join(le(v) for v in x)
def idb(x):
    b=x.encode("ascii");return p32(len(b))+b
def axes(c,v):
    return b"".join(p32(1)+idb(a)+be(x) for a,x in (("utility.net",v),("risk.tail",c["risk_q32"]),("resource.optimization",c["resource_cost_q32"]),("utility.net",c["uncertainty_q32"])))
def units(req):
    return json.dumps({"utility":req["utility_unit"],"risk":req["risk_unit"],"resource":req["resource_unit"],"fixed_point":"signed-Q32-nearest-ties-even"},sort_keys=True,separators=(",",":")).encode()
def expected_profile(req,axis_digest,units_digest):
    return (b"hepta.ndu.utility-profile.v1"+idb("hia.compiler.v1")+axis_digest+units_digest+
       p32(1)+idb("utility.net")+b"\0"+p32(1)+idb("risk.tail")+be(req["risk_ceiling_q32"])+
       p32(1)+idb("resource.optimization")+be(req["resource_budget_q32"])+p32(1)+idb("hia.compiler"))
def expected_policy():
    return (b"hepta.ndu.evaluation-policy.v2"+idb("hia.compiler.complete-path.v1")+
        b"".join(p32(1)+idb(a)+b"\0" for a in ("utility.net","risk.tail","resource.optimization","utility.net"))+
        p32(1)+idb("utility.net")+be(0))
def row(c,v,dig):
    raw=c["id"].encode("ascii")
    require(1<=len(raw)<=128,"test stable ID length")
    return le(len(raw))+raw.ljust(128,b"\0")+words(int(c["verified"]),v,c["risk_q32"],c["resource_cost_q32"],c["uncertainty_q32"])+dig
def build(source,params,name,out,extent):
    raw=source.read_bytes();p=assemble_program(raw);manifest=tuple((key,extent) for key in sorted(params))
    image=emit_program_machine(p,foreign_buffer_exports=manifest)
    require(set(params)<=set(image.exports) and image.foreign_buffer_exports==manifest,"explicit ABI manifest")
    lib=out/(name+".so");(out/(name+".o")).write_bytes(image.object_bytes)
    compile_program_machine(image,program=p,output=lib,kind="shared",linker="ld")
    data=lib.read_bytes();sigs={n:{"params":types,"returns":["u32"],"abi":PROFILE,"max_buffer_bytes":extent} for n,types in params.items()}
    return p,data,manifest,sigs,{"source_sha256":sha(raw),"core_sha256":p.sha256,"object_sha256":image.sha256,"linked_sha256":sha(data)}
def owned(fn,types,inputs):
    g=b"\xc3"*32;bufs=[ctypes.create_string_buffer(g+x+g,len(x)+64) for x in inputs]
    args=[v for b,raw in zip(bufs,inputs,strict=True) for v in (ctypes.addressof(b)+32,len(raw))]
    packed=int(fn(*args));require(packed>>32==0,("native ABI refusal",packed))
    outputs=[]
    for kind,raw,b in zip(types,inputs,bufs,strict=True):
        require(b.raw[:32]==g and b.raw[-32:]==g,"owner canary")
        value=b.raw[32:-32]
        if kind=="readbuf":require(value==raw,"immutable input")
        else:outputs.append(value)
    return packed&0xffffffff,outputs
def cases():
    rows=rank_mod.cases()
    def append(name,cs,cap=Q,budget=S):
        r=json.loads(json.dumps(rows[0]["request"]))
        r["snapshot_digest"]=sha(name.encode());r["generation"]=17
        r["risk_ceiling_q32"]=cap;r["resource_budget_q32"]=budget
        r["candidates"]=[rank_mod.candidate(name,"abstain")]+cs
        rows.append({"id":name,"request":r,"error":None,"rank_status":None})
    append("stable-id-boundary",[rank_mod.candidate("stable-id-boundary",n,1) for n in ("A","a","a-","a0","a:","a_","a.z","Z"*128)])
    append("max-count-long-tie",[rank_mod.candidate("max-count-long-tie","X"*125+f"{i:03}",0) for i in range(127)])
    return rows
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("oracle-hepta-root","identity","output"):ap.add_argument("--"+name,type=Path,required=True)
    a=ap.parse_args();out=a.output.resolve();out.mkdir(exist_ok=False,parents=True)
    def save(name,data):(out/name).write_text(json.dumps(data,indent=2,sort_keys=True)+"\n")
    started=time.monotonic_ns();requests=cases();save("original-requests.json",requests)
    subprocess.run([sys.executable,"-B",str(HERE.parent/"hia_ndu_q32_rank_20261224/original_oracle.py"),
      "--oracle-hepta-root",str(a.oracle_hepta_root.resolve()),"--identity",str(a.identity.resolve()),
      "--cases",str(out/"original-requests.json"),"--output",str(out/"original-responses.json")],check=True,timeout=120)
    original=json.loads((out/"original-responses.json").read_bytes())
    p,path_data,pm,ps,pi=build(HERE.parent/"hia_ndu_q32_numeric_path_20261224/q32_path.hepta",{"q32_numeric_path":["readbuf","mutbuf"]},"path",out,16384)
    rank,rank_data,rm,rs,ri=build(HERE.parent/"hia_ndu_q32_rank_20261224/q32_rank.hepta",{"q32_rank":["readbuf","mutbuf"],"q32_abstain_path":["readbuf"]},"rank",out,16384)
    receipt,receipt_data,rem,res,rei=build(HERE.parent/"hia_ndu_q32_receipt_20261224/q32_receipt_frame.hepta",{"q32_receipt_frame":["readbuf","mutbuf"]},"receipt",out,65536)
    _sha,sha_data,hm,hs,hi=build(ROOT/"examples/hia_bootstrap/sha256.hepta",{"f0":["readbuf","mutbuf","mutbuf"]},"hash",out,1<<20)
    functions={"bound_frame":["readbuf","mutbuf"],"contribution_frame":["readbuf","mutbuf"],"eval_frame":["readbuf","readbuf","readbuf","mutbuf"],
               "evaluation_v2_frame":["readbuf","mutbuf"],"policy_frame":["mutbuf"],"profile_frame":["readbuf","mutbuf"]}
    prog,data,manifest,sigs,ei=build(HERE/"q32_evaluation_digest.hepta",functions,"evaluation",out,131072)
    old={x["name"]:x for m in (receipt,rank) for x in m.as_dict()["functions"] if x["name"] in ("word","digest_nonzero","in_bounds","rank_row")}
    require(old=={x["name"]:x for x in prog.as_dict()["functions"] if x["name"] in old},"exact previous helpers drift")
    counts={"native_sha":0,"native_path":0,"native_receipt":0,"native_rank":0,"native_abstain_guard":0}
    stages={n:0 for n in functions};controls=[];observations=[];accepted=0;refused=0;sample=None;largest=None
    with _sealed_native_functions(path_data,ps) as np,_sealed_native_functions(rank_data,rs) as nr,_sealed_native_functions(receipt_data,res) as nre,_sealed_native_functions(sha_data,hs) as nh,_sealed_native_functions(data,sigs) as ne:
        def native_sha(raw):
            counts["native_sha"]+=1
            code,outb=owned(nh["f0"],hs["f0"]["params"],[raw,b"\xa5"*32,b"\x5a"*1088])
            require(code==32 and outb[0]==hashlib.sha256(raw).digest(),"actual HIA SHA exact independent comparison")
            return outb[0]
        def frame(name,inputs,expected,status=0,control=True):
            types=functions[name]
            all_inputs=inputs+[b"\xa5"*len(expected)]
            code,ret=owned(ne[name],types,all_inputs);stages[name]+=1
            require(code==status and ret==[expected],(name,code,status,sha(ret[0]),sha(expected),len(expected)))
            if control:
                exp={"status":"returned","values":[status],"buffers":[buffer_observation(i,t,expected if t=="mutbuf" else raw) for i,(t,raw) in enumerate(zip(types,all_inputs,strict=True))]}
                controls.append({"function":name,"arguments":[{"bytes_hex":x.hex()} for x in all_inputs],"expected":exp})
            return ret[0]
        for item,result in zip(requests,original["rows"],strict=True):
            require(item["id"]==result["id"],"original order")
            if item["error"]:
                require(result["status"]=="refused" and item["error"].lower() in result["error"].lower(),(item["id"],result))
                refused+=1;continue
            require(result["status"]=="returned",(item["id"],result));r=result["response"];req=item["request"];accepted+=1
            require(r["authority"]=="DENY_ALL" and r["safety_certificate"] is False,"original no authority")
            request_raw=json.dumps(req,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
            reqdig=native_sha(request_raw);require(reqdig.hex()==r["request_digest"],"native exact original request bytes hash")
            udig=native_sha(units(req));axisdig=native_sha(b"utility.net/risk.tail/resource.optimization.v1")
            profile_input=axisdig+udig+words(req["risk_ceiling_q32"],req["resource_budget_q32"])
            profile_bytes=frame("profile_frame",[profile_input],expected_profile(req,axisdig,udig));profile=native_sha(profile_bytes)
            require(profile.hex()==r["utility_profile_digest"],("actual original profile digest",profile.hex(),r["utility_profile_digest"]))
            policy_bytes=frame("policy_frame",[],expected_policy());policy=native_sha(policy_bytes)
            require(policy.hex()==r["evaluation_policy_digest"],"actual original policy digest")
            ids=sorted(c["id"] for c in req["candidates"]);candidates={c["id"]:c for c in req["candidates"]}
            values={};supports={};row_records=[];rank_fields=[]
            objective=bytes.fromhex(req["objective_digest"]);snapshot=bytes.fromhex(req["snapshot_digest"])
            for name in ids:
                c=candidates[name];n=len(c["events"])
                raw=receipt_mod.path_input(c)
                code,ret=owned(np["q32_numeric_path"],ps["q32_numeric_path"]["params"],[raw,b"\xa5"*8*(n+1)])
                counts["native_path"]+=1;require(code==0,"actual admitted numeric path")
                vals=list(struct.unpack("<"+"q"*(n+1),ret[0]));v=vals[0];values[name]=v
                if name=="abstain":
                    code,_=owned(nr["q32_abstain_path"],rs["q32_abstain_path"]["params"],[raw]);counts["native_abstain_guard"]+=1
                    require(code==0,"actual zero-effect abstain guard")
                real=next(p for p in r["paths"] if p["id"]==name)
                require(vals==real["values_q32"],"complete actual original numeric path")
                context=objective+native_sha(snapshot+name.encode())+native_sha(b"hia.ndu.discounted-path.q32.v1")+udig+bytes.fromhex(c["support_digest"])
                rawreceipt=receipt_mod.receipt_input(context,c,vals,"little")
                expectedreceipt=b"hepta.ndu.recursive-utility.scalar.q32.v1"+receipt_mod.receipt_input(context,c,vals,"big")
                rc,rb=owned(nre["q32_receipt_frame"],res["q32_receipt_frame"]["params"],[rawreceipt,b"\xa5"*len(expectedreceipt)])
                counts["native_receipt"]+=1;require(rc==0 and rb==[expectedreceipt],"actual native receipt frame")
                recursive=native_sha(rb[0]);require(recursive.hex()==real["recursive_evidence_digest"],"actual original receipt digest")
                bound_raw=reqdig+snapshot+bytes.fromhex(c["verification_digest"])+bytes.fromhex(c["support_digest"])+recursive
                bound_bytes=frame("bound_frame",[bound_raw],b"hia.ndu.compiler-candidate.v1\0"+bound_raw)
                bound=native_sha(bound_bytes)
                contrib_input=objective+le(req["generation"])+row(c,v,bound)
                expected_contrib=(b"hepta.ndu.contribution.v1"+idb(name)+idb("hia.compiler")+objective+be(req["generation"])+
                                  bytes([int(not c["verified"])])+axes(c,v)+bound)
                contrib_bytes=frame("contribution_frame",[contrib_input],expected_contrib)
                support=native_sha(native_sha(contrib_bytes));supports[name]=support
                row_records.append(row(c,v,support));rank_fields.extend((v,int(c["verified"]),c["risk_q32"],c["resource_cost_q32"],c["uncertainty_q32"]))
            rank_input=words(len(ids),ids.index("abstain"),req["risk_ceiling_q32"],req["resource_budget_q32"],*rank_fields)
            expected_rank=rank_mod.projection_to_rank(r,ids)
            code,rr=owned(nr["q32_rank"],rs["q32_rank"]["params"],[rank_input,b"\xa5"*len(expected_rank)]);counts["native_rank"]+=1
            require(code==0 and rr==[expected_rank],"actual native rank vs original output")
            rank_output=rr[0];disp=struct.unpack_from("<Q",rank_output)[0]
            # Only comparison oracle serializes the original Rust decisions.
            def candidate_record(name):return idb(name)+axes(candidates[name],values[name])+supports[name]+b"\0"
            expected=(b"hepta.ndu.evaluation.v1"+objective+profile+b"\0"+be(req["generation"])+bytes([rank_mod.DISPOSITIONS.index(r["disposition"])])+
                p32(len(r["evaluated_candidate_ids"]))+b"".join(candidate_record(n) for n in r["evaluated_candidate_ids"])+
                p32(len(r["rejected"]))+b"".join(idb(x["id"])+p32(len(x["reasons"]))+bytes(rank_mod.REASONS.index(t) for t in x["reasons"]) for x in r["rejected"])+
                p32(len(r["pareto_candidate_ids"]))+b"".join(candidate_record(n) for n in r["pareto_candidate_ids"])+
                (b"\0" if r["advisory_candidate_id"] is None else b"\1"+idb(r["advisory_candidate_id"])))
            row_input=objective+profile+le(req["generation"])+b"".join(row_records)
            actual=frame("eval_frame",[row_input,rank_input,rank_output],expected)
            base=native_sha(actual)
            v2=frame("evaluation_v2_frame",[base+policy+le(disp)],b"hepta.ndu.evaluation.v2"+base+policy+bytes([disp]))
            digest=native_sha(v2)
            require(digest.hex()==r["evaluation_digest"],("final actual Rust evaluation digest",item["id"],digest.hex(),r["evaluation_digest"]))
            observations.append({"id":item["id"],"candidates":len(ids),"actual_native_frame_bytes":len(actual),"base_digest":base.hex(),
               "actual_native_v2_digest":digest.hex(),"original_rust_v2_digest":r["evaluation_digest"],"policy_digest":policy.hex(),"profile_digest":profile.hex(),
               "native_rank_sha256":sha(rank_output),"original_disposition":r["disposition"]})
            if sample is None and item["id"]=="positive-tie":
                sample=(row_input,rank_input,rank_output,len(expected),profile_input,profile_bytes,contrib_input,expected_contrib,bound_raw,bound_bytes,base,policy,disp)
            if largest is None or len(actual)>largest["bytes"]:
                largest={"id":item["id"],"bytes":len(actual),"frame_sha256":sha(actual),"native_v2_digest":digest.hex(),"rust_v2_digest":r["evaluation_digest"],"native_frame_hex":actual.hex()}
        require(sample is not None and largest is not None,"actual sample missing")
        rows,rin,rout,length,pin,pout,cin,cout,bin,bout,base,pol,disp=sample
        def edit(raw,off,data):return raw[:off]+data+raw[off+len(data):]
        # Byte and order controls are not original wire requests. They must fail
        # before any native frame writes despite a valid initial native rank.
        negative=0
        for name,ins,sz in (
            ("rank-mask",[rows,rin,edit(rout,32,le(7))],length),
            ("frontier-flag",[rows,rin,edit(rout,40,le(1 if int.from_bytes(rout[40:48],"little")==0 else 0))],length),
            ("wrong-disposition",[rows,rin,edit(rout,0,le(0))],length),
            ("wrong-selected",[rows,rin,edit(rout,8,le(0))],length),
            ("wrong-count",[rows,rin,edit(rout,16,le(99))],length),
            ("wrong-rank-meta",[edit(rows,72+144,le(0x1234)),rin,rout],length),
            ("unsorted-rows",[rows[:72]+rows[280:488]+rows[72:280]+rows[488:],rin,rout],length),
            ("invalid-id",[edit(rows,80,b"!"),rin,rout],length),
            ("bad-padding",[edit(rows,80+127,b"X"),rin,rout],length),
            ("zero-support",[edit(rows,72+176,b"\0"*32),rin,rout],length),
            ("zero-objective",[edit(rows,0,b"\0"*32),rin,rout],length),
            ("zero-profile",[edit(rows,32,b"\0"*32),rin,rout],length),
            ("zero-generation",[edit(rows,64,le(0)),rin,rout],length),
            ("short-output",[rows,rin,rout],length-1),
            ("short-input",[rows[:-1],rin,rout],length),
            ("short-rank",[rows,rin,rout[:-1]],length),
            ("bad-abstain-ordinal",[rows,edit(rin,8,le(99)),rout],length)):
            frame("eval_frame",ins,b"\xa5"*sz,1);negative+=1
        for name,ins,sz in (("profile_frame",[edit(pin,64,le(Q+1))],len(pout)),("profile_frame",[pin],len(pout)-1),
                        ("contribution_frame",[edit(cin,32,le(0))],len(cout)),("contribution_frame",[edit(cin,48,b"!")],len(cout)),
                        ("bound_frame",[edit(bin,0,b"\0"*32)],len(bout)),("policy_frame",[],len(expected_policy())-1),
                        ("evaluation_v2_frame",[base+pol+le(3)],len(b"hepta.ndu.evaluation.v2")+65)):
            frame(name,ins,b"\xa5"*sz,1);negative+=1
    save("native-observations.json",observations);save("largest-observed.json",largest);save("native-frame-cases.json",controls)
    # Independently observe every actual native frame and refusal under
    # unchanged per-partition VM and disposable Direct deadlines.
    vm_cases=controls
    # Split by byte extent, to retain both max-count proofs without making
    # the ordinary finite VM timing budget larger.
    vm_small=[x for x in vm_cases if sum(len(a["bytes_hex"]) for a in x["arguments"])<120000]
    vm_large=[x for x in vm_cases if x not in vm_small]
    # runner input wire is capped at 8 MiB; use fixed 128-record batches.
    def verify(arm,items,fn):
        total=0
        for off in range(0,len(items),128):
            segment=items[off:off+128];r=fn(segment)
            require(r["status"]=="returned" and r["termination_confirmed"] and r["report"]["complete"],(arm,off,r["status"]))
            for expected,actual in zip(segment,r["report"]["observations"],strict=True):
                require(not actual.get("mismatch",False) and {k:actual[k] for k in expected["expected"]}==expected["expected"],(arm,off,expected["function"],actual))
            save(arm+"-"+str(off)+".json",r);total+=len(segment)
        return total
    npass=verify("disposable-native",controls,lambda c:run_native_batch(data,sigs,c,timeout_ms=60000,memory_bytes=512*1024*1024,foreign_buffer_exports=manifest))
    vpass=verify("vm-small",vm_small,lambda c:run_reference_batch(prog,c,timeout_ms=60000,memory_bytes=512*1024*1024,foreign_buffer_exports=manifest))
    vpass+=verify("vm-large",vm_large,lambda c:run_reference_batch(prog,c,timeout_ms=60000,memory_bytes=512*1024*1024,foreign_buffer_exports=manifest))
    report={"schema":"hepta.hia.experimental.ndu-q32-evaluation-digest.v1","status":"completed","authority":"DENY_ALL",
       "original_accepted":accepted,"original_upstream_refused":refused,"actual_call_counts":counts,"actual_native_frame_stages":stages,
       "actual_no_write_frame_refusals":negative,"native_disposable_frames":npass,"vm_frames":vpass,"complete_original_final_v2_digests_equal":accepted,
       "largest_native_frame_bytes":largest["bytes"],"largest_native_v2_digest":largest["native_v2_digest"],"largest_native_frame_id":largest["id"],
       "original_identity":original["original_identity"],"original_binary_sha256":original["binary_sha256"],"original_build_receipt_sha256":original["build_receipt_sha256"],
       "evaluation":ei,"previous_native_path":pi,"previous_native_rank":ri,"previous_native_receipt":rei,"existing_native_sha":hi,
       "scope":"fixed original one-organ complete-path policy and evaluation digest for admitted immutable typed inputs; original request wire/provenance/auth/adoption externally owned",
       "wall_ns":time.monotonic_ns()-started}
    save("report.json",report);print(json.dumps(report,indent=2,sort_keys=True))
if __name__=="__main__":main()
