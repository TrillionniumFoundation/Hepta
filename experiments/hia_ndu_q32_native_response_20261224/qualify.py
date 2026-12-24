"""Actual same-owner original raw request through native advisory response JSON."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,struct,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location("owner_test",HERE.parent/"hia_ndu_q32_owned_wire_20261224/qualify.py");own=importlib.util.module_from_spec(spec);spec.loader.exec_module(own)
prev=own.prev;ev=own.ev;rank=own.rank;receipt=own.receipt
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine,compile_program_machine
from hepta.hia_agent_runner import _sealed_native_functions,run_native_batch,run_reference_batch
from hepta.hia_agent_buffers import buffer_observation
from hepta.hia_json_decode_native import arena_sizes
from hepta.hia_json_preflight_native import scratch_sizes
from contextlib import ExitStack
def require(x,msg):
    if not x:raise RuntimeError(msg)
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ("oracle-hepta-root","identity","output"):ap.add_argument("--"+n,type=Path,required=True)
    ap.add_argument("--measured-cases",type=Path)
    ap.add_argument("--bounded-model-cases",type=Path)
    a=ap.parse_args();out=a.output.resolve();out.mkdir(exist_ok=False,parents=True)
    def save(n,x):(out/n).write_text(json.dumps(x,indent=2,sort_keys=True)+"\n")
    start=time.monotonic_ns()
    rows=[c for c in own.cases() if c["expected"]=="accepted"]
    fixture=json.loads(bytes.fromhex(next(c for c in rows if c["id"]=="only-abstain")["wire_hex"]))
    fixture["generation"]=(1<<64)-1;fixture["risk_ceiling_q32"]=1<<32;fixture["resource_budget_q32"]=(1<<63)-1
    fixture["snapshot_digest"]=hashlib.sha256(b"response-decimal-boundary").hexdigest()
    fixture["candidates"]=[rank.candidate("response-decimal-boundary","Z"*128,-ev.L,True,ev.Q,ev.S,ev.Q),
       rank.candidate("response-decimal-boundary","A",ev.L,True,0,0,0),rank.candidate("response-decimal-boundary","abstain")]
    rows.append({"id":"decimal-boundary","profile":own.P128,"expected":"accepted","wire_hex":prev.canonical(fixture).hex()})
    measured_digest=None
    if a.measured_cases is not None:
        raw_measured=a.measured_cases.read_bytes();measured_digest=hashlib.sha256(raw_measured).hexdigest()
        require(measured_digest=="bd8194add358a986354b588eadbcfba8451a459f0fef412064c44ee3df73f336","exact measured optimization fixture identity")
        extras=json.loads(raw_measured);require(len(extras)==6 and all(x["expected"]=="accepted" for x in extras),"exact measured cases")
        rows.extend(extras)
    bounded_model_digest=None
    if a.bounded_model_cases is not None:
        bounded=a.bounded_model_cases.read_bytes();bounded_model_digest=hashlib.sha256(bounded).hexdigest()
        require(bounded_model_digest=="192e5f97376a13ff0320d4b6ff0a36610a152bc6b4e6170ce247efe36a9adac5","exact separately modeled fixture identity")
        extra=json.loads(bounded);require(len(extra)==6 and all(x["expected"]=="accepted" for x in extra),"explicit bounded model cases")
        rows.extend(extra)
    save("raw-cases.json",rows)
    subprocess.run([sys.executable,"-B",str(HERE.parent/"hia_ndu_q32_wire_binding_20261224/original_raw_oracle.py"),
       "--oracle-hepta-root",str(a.oracle_hepta_root.resolve()),"--identity",str(a.identity.resolve()),
       "--cases",str(out/"raw-cases.json"),"--output",str(out/"original-raw-responses.json")],check=True,timeout=120)
    original=json.loads((out/"original-raw-responses.json").read_bytes())
    raw=(HERE.parent/"hia_ndu_q32_owned_wire_20261224/q32_owned_wire.hepta").read_bytes();p=assemble_program(raw);img=emit_program_machine(p,foreign_buffer_exports=own.MANIFEST)
    lib=out/"owner.so";compile_program_machine(img,program=p,output=lib,kind="shared",linker="ld")
    def build(path,params,name,extent):return ev.build(path,params,name,out,extent)
    _,pd,pm,ps,pi=build(HERE.parent/"hia_ndu_q32_numeric_path_20261224/q32_path.hepta",{"q32_numeric_path":["readbuf","mutbuf"]},"path",16384)
    _,rd,rm,rs,ri=build(HERE.parent/"hia_ndu_q32_rank_20261224/q32_rank.hepta",{"q32_rank":["readbuf","mutbuf"],"q32_abstain_path":["readbuf"]},"rank",16384)
    _,red,rem,res,rei=build(HERE.parent/"hia_ndu_q32_receipt_20261224/q32_receipt_frame.hepta",{"q32_receipt_frame":["readbuf","mutbuf"]},"receipt",65536)
    _,hd,hm,hs,hi=build(ROOT/"examples/hia_bootstrap/sha256.hepta",{"f0":["readbuf","mutbuf","mutbuf"]},"sha",1<<20)
    _,ed,em,es,ei=build(HERE.parent/"hia_ndu_q32_evaluation_digest_20261224/q32_evaluation_digest.hepta",
       {"bound_frame":["readbuf","mutbuf"],"contribution_frame":["readbuf","mutbuf"],"eval_frame":["readbuf","readbuf","readbuf","mutbuf"],
        "evaluation_v2_frame":["readbuf","mutbuf"],"policy_frame":["mutbuf"],"profile_frame":["readbuf","mutbuf"]},"evaluation",131072)
    rp,rdata,rmf,rsf,rid=build(HERE/"q32_native_response.hepta",
       {"native_response":["readbuf","readbuf","readbuf","mutbuf"]},"response",1<<20)
    _,canondata,canonmf,canonsig,canonid=build(ROOT/"examples/hia_bootstrap/json_canonical.hepta",{"f0":["readbuf","mutbuf","mutbuf"]},"canonical",1<<20)
    counts={"owner":0,"path":0,"receipt":0,"rank":0,"sha":0,"evaluation_frame":0,"abstain_guard":0,"response":0,"response_canonical":0};observations=[];controls=[];sample=None
    provider_inputs=[img.sha256,pi["object_sha256"],ri["object_sha256"],rei["object_sha256"],hi["object_sha256"],ei["object_sha256"],rid["object_sha256"]]
    with ExitStack() as stack:
        owner,path,ran,rec,hashf,evalf,response,canonicalf=[stack.enter_context(_sealed_native_functions(data,sigs)) for data,sigs in ((lib.read_bytes(),own.signatures()),(pd,ps),(rd,rs),(red,res),(hd,hs),(ed,es),(rdata,rsf),(canondata,canonsig))]
        def h(x):
            code,b=prev.own(hashf["f0"],hs["f0"]["params"],[x,b"\xa5"*32,b"\x5a"*1088]);counts["sha"]+=1
            require(code==32 and b[0]==hashlib.sha256(x).digest(),"actual native SHA comparison")
            return b[0]
        def frame(name,inputs,expected):
            code,b=prev.own(evalf[name],es[name]["params"],inputs+[b"\xa5"*len(expected)]);counts["evaluation_frame"]+=1
            require(code==0 and b==[expected],("actual native frame",name,code));return b[0]
        provider=h(b"hepta.hia.experimental.ndu-native-provider-binding.v1\0"+b"".join(bytes.fromhex(x) for x in provider_inputs))
        own_identity={"authority":"DENY_ALL","profile":"hia-direct-q32-owned-advisory-v1","provider_binding_digest":provider.hex(),
                      "safety_certificate":False,"schema":"hepta.hia.experimental.ndu-native-identity.v1"}
        def serialize(snapshot,rin,rout,expected,code=None,size=None,keep=True):
            init=b"\xa5"*(len(expected) if size is None else size)
            actual,b=prev.own(response["native_response"],rsf["native_response"]["params"],[snapshot,rin,rout,init]);counts["response"]+=1
            wanted=len(expected) if code is None else code
            expected_output=expected+init[len(expected):] if code is None else init
            require(actual==wanted and b==[expected_output],("actual HIA response bytes/status",actual,wanted,hashlib.sha256(b[0]).hexdigest(),hashlib.sha256(expected_output).hexdigest()))
            if keep:controls.append({"function":"native_response","arguments":[{"bytes_hex":x.hex()} for x in (snapshot,rin,rout,init)],
               "expected":{"status":"returned","values":[wanted],"buffers":[buffer_observation(i,t,v) for i,(t,v) in enumerate(zip(rsf["native_response"]["params"],(snapshot,rin,rout,expected_output),strict=True))]}})
            return b[0][:actual] if code is None else b[0]
        for c,z in zip(rows,original["rows"],strict=True):
            require(c["id"]==z["id"],"exact original observation order")
            if z["status"]=="refused":
                require(c["id"].startswith("measured_usage_"),(c["id"],z))
                raw_measured=bytes.fromhex(c["wire_hex"]);profile=c["profile"];budget=own.CAPS[profile][3]
                shape=own.borrowed(owner[profile],raw_measured,b"",0,0,budget);counts["owner"]+=1
                header=own.borrowed(owner[profile],raw_measured,b"\xa5"*240,1,0,budget);counts["owner"]+=1
                initial=b"\xa5"*41208
                abi,code,returned=own.borrowed(owner[profile],raw_measured,initial,2,0,budget);counts["owner"]+=1
                require(shape[:2]==(0,0) and header[:2]==(0,240) and abi==0 and returned==initial,"actual unchanged measured refusal")
                expected_code=4294967011 if "abstain must be" in z["error"] else 4294967010
                require(code==expected_code,(c["id"],code,z["error"]))
                observations.append({"id":c["id"],"profile":profile,"wire_bytes":len(raw_measured),"original_refused":True,
                   "original_error":z["error"],"actual_native_candidate_refusal":code,"actual_no_write":True,
                   "advisory_candidate_id":None,"recommendation_exists":False,"scope":"exact fixture refused before ranking; no response synthesized"})
                continue
            r=z["response"]
            profile=c["profile"];wire=bytes.fromhex(c["wire_hex"]);budget=own.CAPS[profile][3]
            def project(role,ordinal,size):
                abi,code,b=own.borrowed(owner[profile],wire,b"\xa5"*size,role,ordinal,budget);counts["owner"]+=1
                require(abi==0 and code<4294966981,("actual private owned projection",c["id"],role,code));return code,b
            code,_=project(0,0,0);require(code==0,"shape")
            code,header=project(1,0,240);require(code==240,"header");req,n=prev.header_materialize(header)
            values={}
            for i in range(n):
                code,b=project(2,i,41208);require(248<=code<=41208 and b[code:]==b"\xa5"*(41208-code),"exact native candidate prefix")
                candidate=prev.candidate_materialize(b[:code]);req["candidates"].append(candidate)
                pathin=receipt.path_input(candidate)
                status,v=prev.own(path["q32_numeric_path"],ps["q32_numeric_path"]["params"],[pathin,b"\xa5"*8*(len(candidate["events"])+1)]);counts["path"]+=1
                require(status==0,"native projected numeric path");values[candidate["id"]]=list(struct.unpack("<"+"q"*(len(candidate["events"])+1),v[0]))
            code,_=project(3,0,0);require(code==0,"native finish")
            require(req==json.loads(wire),"independent exact raw typed fields")
            obj=bytes.fromhex(req["objective_digest"]);snapshot=bytes.fromhex(req["snapshot_digest"])
            request=h(wire);require(request.hex()==r["request_digest"],"exact original raw hash")
            units=h(ev.units(req));axis=h(b"utility.net/risk.tail/resource.optimization.v1")
            profile_digest=h(frame("profile_frame",[axis+units+ev.words(req["risk_ceiling_q32"],req["resource_budget_q32"])],ev.expected_profile(req,axis,units)))
            policy=h(frame("policy_frame",[],ev.expected_policy()))
            require(profile_digest.hex()==r["utility_profile_digest"] and policy.hex()==r["evaluation_policy_digest"],"original fixed profile/policy")
            ids=sorted(q["id"] for q in req["candidates"]);byid={q["id"]:q for q in req["candidates"]}
            rr=[];rf=[];supports={};v0={};recursives={}
            for name in ids:
                q=byid[name];vals=values[name];v0[name]=vals[0]
                if name=="abstain":
                    code,b=prev.own(ran["q32_abstain_path"],rs["q32_abstain_path"]["params"],[receipt.path_input(q)]);counts["abstain_guard"]+=1;require(code==0,"actual abstain")
                ctx=obj+h(snapshot+name.encode())+h(b"hia.ndu.discounted-path.q32.v1")+units+bytes.fromhex(q["support_digest"])
                rawframe=receipt.receipt_input(ctx,q,vals,"little");expected=b"hepta.ndu.recursive-utility.scalar.q32.v1"+receipt.receipt_input(ctx,q,vals,"big")
                code,b=prev.own(rec["q32_receipt_frame"],res["q32_receipt_frame"]["params"],[rawframe,b"\xa5"*len(expected)]);counts["receipt"]+=1
                require(code==0 and b==[expected],"actual recursive frame");recursive=h(b[0]);recursives[name]=recursive
                real=next(x for x in r["paths"] if x["id"]==name)
                require(vals==real["values_q32"] and recursive.hex()==real["recursive_evidence_digest"],"original numeric+receipt")
                br=request+snapshot+bytes.fromhex(q["verification_digest"])+bytes.fromhex(q["support_digest"])+recursive
                bound=h(frame("bound_frame",[br],b"hia.ndu.compiler-candidate.v1\0"+br))
                conin=obj+ev.le(req["generation"])+ev.row(q,vals[0],bound)
                want=b"hepta.ndu.contribution.v1"+ev.idb(name)+ev.idb("hia.compiler")+obj+ev.be(req["generation"])+bytes([int(not q["verified"])])+ev.axes(q,vals[0])+bound
                support=h(h(frame("contribution_frame",[conin],want)));supports[name]=support
                rr.append(ev.row(q,vals[0],support));rf.extend((vals[0],int(q["verified"]),q["risk_q32"],q["resource_cost_q32"],q["uncertainty_q32"]))
            rin=ev.words(len(ids),ids.index("abstain"),req["risk_ceiling_q32"],req["resource_budget_q32"],*rf)
            oracle_rank=rank.projection_to_rank(r,ids)
            code,b=prev.own(ran["q32_rank"],rs["q32_rank"]["params"],[rin,b"\xa5"*len(oracle_rank)]);counts["rank"]+=1
            require(code==0 and b==[oracle_rank],"actual native rank");rout=b[0];disp=struct.unpack_from("<Q",rout)[0]
            def candidate(n):return ev.idb(n)+ev.axes(byid[n],v0[n])+supports[n]+b"\0"
            expect=b"hepta.ndu.evaluation.v1"+obj+profile_digest+b"\0"+ev.be(req["generation"])+bytes([rank.DISPOSITIONS.index(r["disposition"])])+ev.p32(len(r["evaluated_candidate_ids"]))+b"".join(candidate(n) for n in r["evaluated_candidate_ids"])+ev.p32(len(r["rejected"]))+b"".join(ev.idb(q["id"])+ev.p32(len(q["reasons"]))+bytes(rank.REASONS.index(t) for t in q["reasons"]) for q in r["rejected"])+ev.p32(len(r["pareto_candidate_ids"]))+b"".join(candidate(n) for n in r["pareto_candidate_ids"])+(b"\0" if r["advisory_candidate_id"] is None else b"\1"+ev.idb(r["advisory_candidate_id"]))
            base=h(frame("eval_frame",[obj+profile_digest+ev.le(req["generation"])+b"".join(rr),rin,rout],expect))
            final=h(frame("evaluation_v2_frame",[base+policy+ev.le(disp)],b"hepta.ndu.evaluation.v2"+base+policy+bytes([disp])))
            require(final.hex()==r["evaluation_digest"],"exact genuine original final v2")
            # Actual native stage bytes, not original response values, feed
            # the selected wire serializer. Original response is test oracle.
            rrows=[];vbytes=[];index=0;original_order=[q["id"] for q in req["candidates"]]
            for name in ids:
                q=byid[name];val=values[name];ib=name.encode("ascii")
                row=(ev.le(len(ib))+ib.ljust(128,b"\0")+ev.le(original_order.index(name))+ev.le(int(q["verified"]))+
                     bytes.fromhex(q["verification_digest"])+bytes.fromhex(q["support_digest"])+recursives[name]+
                     ev.words(q["risk_q32"],q["resource_cost_q32"],q["uncertainty_q32"],len(val)-1,index,0))
                require(len(row)==296,"exact response row extent")
                rrows.append(row);vbytes.append(ev.words(*val));index+=len(val)
            snapshot=(request+obj+bytes.fromhex(req["snapshot_digest"])+policy+profile_digest+final+provider+
                      ev.words(req["generation"],n,index)+b"".join(rrows)+b"".join(vbytes))
            oracle={**r,"schema":"hepta.hia.experimental.ndu-response.v1","identity":own_identity}
            expected=json.dumps(oracle,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
            wire_out=serialize(snapshot,rin,rout,expected,size=len(expected)+13 if c["id"]=="positive-tie" else len(expected))
            require(wire_out==expected and json.loads(wire_out)==oracle and b'"rustc"' not in wire_out,"exact native original semantic JSON")
            # Independent existing native JSON canonicalizer verifies UTF8,
            # lexical numbers and the selected emitted canonical bytes.
            arena,work=arena_sizes(len(wire_out),8192,16);key,_=scratch_sizes(len(wire_out),8192,16)
            require(max(arena,work,key)<=1<<20,"response native canonical profile")
            ws=bytearray(arena);struct.pack_into("<QQ",ws,48,8192,16)
            status,cb=prev.own(canonicalf["f0"],canonsig["f0"]["params"],[wire_out,bytes(max(len(wire_out),key)),bytes(ws)])
            counts["response_canonical"]+=1;require(status==len(wire_out) and cb[0][:status]==wire_out,"actual HIA response JSON canonical decode")
            if c["id"]=="positive-tie":sample=(snapshot,rin,rout,expected)
            observations.append({"id":c["id"],"wire_bytes":len(wire),"profile":profile,"candidate_count":n,"actual_native_request_sha256":request.hex(),
              "actual_native_v2_digest":final.hex(),"original_v2_digest":r["evaluation_digest"],"native_response_sha256":hashlib.sha256(wire_out).hexdigest(),
              "native_response_bytes":len(wire_out),"all_original_semantic_fields_exact":True,"distinct_experimental_identity":own_identity,
              "disposition":r["disposition"],"advisory_candidate_id":r["advisory_candidate_id"],"pareto_candidate_ids":r["pareto_candidate_ids"],
              "evaluated_candidate_ids":r["evaluated_candidate_ids"],"rejected":r["rejected"]})
        require(sample is not None,"actual response mutation seed")
        snapshot,rin,rout,expected=sample
        def edit(raw,off,x):return raw[:off]+x+raw[off+len(x):]
        vbase=248+struct.unpack_from("<Q",snapshot,232)[0]*296
        negative=0
        for name,s,i,o,size,status in (("zero-provider",edit(snapshot,192,b"\0"*32),rin,rout,len(expected),4294966971),
             ("zero-request-digest",edit(snapshot,0,b"\0"*32),rin,rout,len(expected),4294966971),
             ("bad-generation",edit(snapshot,224,ev.le(0)),rin,rout,len(expected),4294966971),
             ("bad-total",edit(snapshot,240,ev.le(8321)),rin,rout,len(expected),4294966971),
             ("invalid-stable-id",edit(snapshot,256,b"!"),rin,rout,len(expected),4294966971),
             ("bad-padding",edit(snapshot,256+127,b"X"),rin,rout,len(expected),4294966971),
             ("duplicate-original-order",edit(snapshot,248+296+136,snapshot[248+136:248+144]),rin,rout,len(expected),4294966971),
             ("wrong-rank-metadata",edit(snapshot,248+248,ev.le(99)),rin,rout,len(expected),4294966971),
             ("zero-recursive",edit(snapshot,248+216,b"\0"*32),rin,rout,len(expected),4294966971),
             ("nonzero-projection",edit(snapshot,248+288,ev.le(1)),rin,rout,len(expected),4294966971),
             ("wrong-value-offset",edit(snapshot,248+280,ev.le(1)),rin,rout,len(expected),4294966971),
             ("bad-bound",edit(snapshot,vbase,ev.le(ev.L+1)),rin,rout,len(expected),4294966971),
             ("wrong-reason",snapshot,rin,edit(rout,32,ev.le(7)),len(expected),4294966971),
             ("wrong-frontier",snapshot,rin,edit(rout,40,ev.le(1 if int.from_bytes(rout[40:48],"little")==0 else 0)),len(expected),4294966971),
             ("wrong-disposition",snapshot,rin,edit(rout,0,ev.le(0)),len(expected),4294966971),
             ("wrong-selected",snapshot,rin,edit(rout,8,ev.le(0)),len(expected),4294966971),
             ("wrong-count",snapshot,rin,edit(rout,16,ev.le(99)),len(expected),4294966971),
             ("short-response",snapshot,rin,rout,len(expected)-1,4294966972),
             ("short-snapshot",snapshot[:-1],rin,rout,len(expected),4294966971),
             ("short-rank-output",snapshot,rin,rout[:-1],len(expected),4294966971)):
            serialize(s,i,o,b"",status,size);negative+=1
    save("native-response-cases.json",controls)
    def compare(arm,items,fn):
        total=0
        for k in range(0,len(items),8):
            segment=items[k:k+8];z=fn(segment)
            require(z["status"]=="returned" and z["termination_confirmed"] and z["report"]["complete"],(arm,z["status"]))
            for want,got in zip(segment,z["report"]["observations"],strict=True):
                require(not got.get("mismatch",False) and {key:got[key] for key in want["expected"]}==want["expected"],(arm,k,got["status"]))
            save(arm+"-"+str(k)+".json",z);total+=len(segment)
        return total
    native_pass=compare("disposable-native",controls,lambda x:run_native_batch(rdata,rsf,x,timeout_ms=60000,memory_bytes=512*1024*1024,foreign_buffer_exports=rmf))
    vm=[c for c in controls if len(c["arguments"][0]["bytes_hex"])<24000]
    vm_pass=compare("vm",vm,lambda x:run_reference_batch(rp,x,timeout_ms=60000,memory_bytes=512*1024*1024,foreign_buffer_exports=rmf))
    report={"schema":"hepta.hia.experimental.ndu-q32-native-response.v1","authority":"DENY_ALL","status":"completed",
        "complete_original_raw_v2_equal":sum("actual_native_v2_digest" in r for r in observations),"complete_original_semantic_native_response_json_equal":sum("all_original_semantic_fields_exact" in r for r in observations),
        "actual_native_calls":counts,"actual_no_write_refusals":negative,"independent_disposable_response_cases":native_pass,"independent_vm_response_cases":vm_pass,
        "owner_core_sha256":p.sha256,"owner_object_sha256":img.sha256,"response_identity":rid,"native_response_canonicalizer":canonid,
        "provider_binding_input_object_sha256":provider_inputs,"provider_binding_digest":provider.hex(),
        "largest_response_bytes":max(r["native_response_bytes"] for r in observations if "native_response_bytes" in r),"measured_fixture_sha256":measured_digest,
        "measured_fixture_cases":sum(x["id"].startswith("measured_usage_") and not x["id"].startswith("measured_usage_bounded_model_") for x in observations),
        "bounded_model_fixture_sha256":bounded_model_digest,"bounded_model_fixture_cases":sum(x["id"].startswith("measured_usage_bounded_model_") for x in observations),
        "measured_original_refused_native_equal":sum(bool(x.get("original_refused")) for x in observations),
        "measured_risk_sensitivity":"explicit modeled counterfactual; not measured probability" if measured_digest else None,
        "original_identity":original["original_identity"],"original_binary_sha256":original["binary_sha256"],
        "original_build_receipt_sha256":original["build_receipt_sha256"],"observations":observations,"wall_ns":time.monotonic_ns()-start}
    save("report.json",report);print(json.dumps(report,indent=2,sort_keys=True))
if __name__=="__main__":main()
