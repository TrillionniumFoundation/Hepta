"""Compose private raw-wire owner through exact original native v2 result.

Only the typed binary values actually returned by native private-owner calls
feed the already qualified native Q32 path/receipt/rank/digest components.
"""
from pathlib import Path
import argparse,hashlib,importlib.util,json,struct,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location("owner_test",HERE/"qualify.py");own=importlib.util.module_from_spec(spec);spec.loader.exec_module(own)
prev=own.prev;ev=own.ev;rank=own.rank;receipt=own.receipt
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine,compile_program_machine
from hepta.hia_agent_runner import _sealed_native_functions
from contextlib import ExitStack
def require(x,msg):
    if not x:raise RuntimeError(msg)
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ("oracle-hepta-root","identity","output"):ap.add_argument("--"+n,type=Path,required=True)
    a=ap.parse_args();out=a.output.resolve();out.mkdir(exist_ok=False,parents=True)
    def save(n,x):(out/n).write_text(json.dumps(x,indent=2,sort_keys=True)+"\n")
    start=time.monotonic_ns()
    rows=[c for c in own.cases() if c["id"] in ("horizon-512","max-count-long-tie","full-owner-accepted-131073","full-owner-exact-1m","full-owner-eight-horizon512")]
    require(len(rows)==5,"selected original full owner witnesses");save("raw-cases.json",rows)
    subprocess.run([sys.executable,"-B",str(HERE.parent/"hia_ndu_q32_wire_binding_20261224/original_raw_oracle.py"),
       "--oracle-hepta-root",str(a.oracle_hepta_root.resolve()),"--identity",str(a.identity.resolve()),
       "--cases",str(out/"raw-cases.json"),"--output",str(out/"original-raw-responses.json")],check=True,timeout=120)
    original=json.loads((out/"original-raw-responses.json").read_bytes())
    raw=(HERE/"q32_owned_wire.hepta").read_bytes();p=assemble_program(raw);img=emit_program_machine(p,foreign_buffer_exports=own.MANIFEST)
    lib=out/"owner.so";compile_program_machine(img,program=p,output=lib,kind="shared",linker="ld")
    def build(path,params,name,extent):return ev.build(path,params,name,out,extent)
    _,pd,pm,ps,pi=build(HERE.parent/"hia_ndu_q32_numeric_path_20261224/q32_path.hepta",{"q32_numeric_path":["readbuf","mutbuf"]},"path",16384)
    _,rd,rm,rs,ri=build(HERE.parent/"hia_ndu_q32_rank_20261224/q32_rank.hepta",{"q32_rank":["readbuf","mutbuf"],"q32_abstain_path":["readbuf"]},"rank",16384)
    _,red,rem,res,rei=build(HERE.parent/"hia_ndu_q32_receipt_20261224/q32_receipt_frame.hepta",{"q32_receipt_frame":["readbuf","mutbuf"]},"receipt",65536)
    _,hd,hm,hs,hi=build(ROOT/"examples/hia_bootstrap/sha256.hepta",{"f0":["readbuf","mutbuf","mutbuf"]},"sha",1<<20)
    _,ed,em,es,ei=build(HERE.parent/"hia_ndu_q32_evaluation_digest_20261224/q32_evaluation_digest.hepta",
       {"bound_frame":["readbuf","mutbuf"],"contribution_frame":["readbuf","mutbuf"],"eval_frame":["readbuf","readbuf","readbuf","mutbuf"],
        "evaluation_v2_frame":["readbuf","mutbuf"],"policy_frame":["mutbuf"],"profile_frame":["readbuf","mutbuf"]},"evaluation",131072)
    counts={"owner":0,"path":0,"receipt":0,"rank":0,"sha":0,"evaluation_frame":0,"abstain_guard":0};observations=[]
    with ExitStack() as stack:
        owner,path,ran,rec,hashf,evalf=[stack.enter_context(_sealed_native_functions(data,sigs)) for data,sigs in ((lib.read_bytes(),own.signatures()),(pd,ps),(rd,rs),(red,res),(hd,hs),(ed,es))]
        def h(x):
            code,b=prev.own(hashf["f0"],hs["f0"]["params"],[x,b"\xa5"*32,b"\x5a"*1088]);counts["sha"]+=1
            require(code==32 and b[0]==hashlib.sha256(x).digest(),"actual native SHA comparison")
            return b[0]
        def frame(name,inputs,expected):
            code,b=prev.own(evalf[name],es[name]["params"],inputs+[b"\xa5"*len(expected)]);counts["evaluation_frame"]+=1
            require(code==0 and b==[expected],("actual native frame",name,code));return b[0]
        for c,z in zip(rows,original["rows"],strict=True):
            require(c["id"]==z["id"] and z["status"]=="returned",(c["id"],z["status"]));r=z["response"]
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
            rr=[];rf=[];supports={};v0={}
            for name in ids:
                q=byid[name];vals=values[name];v0[name]=vals[0]
                if name=="abstain":
                    code,b=prev.own(ran["q32_abstain_path"],rs["q32_abstain_path"]["params"],[receipt.path_input(q)]);counts["abstain_guard"]+=1;require(code==0,"actual abstain")
                ctx=obj+h(snapshot+name.encode())+h(b"hia.ndu.discounted-path.q32.v1")+units+bytes.fromhex(q["support_digest"])
                rawframe=receipt.receipt_input(ctx,q,vals,"little");expected=b"hepta.ndu.recursive-utility.scalar.q32.v1"+receipt.receipt_input(ctx,q,vals,"big")
                code,b=prev.own(rec["q32_receipt_frame"],res["q32_receipt_frame"]["params"],[rawframe,b"\xa5"*len(expected)]);counts["receipt"]+=1
                require(code==0 and b==[expected],"actual recursive frame");recursive=h(b[0])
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
            observations.append({"id":c["id"],"wire_bytes":len(wire),"profile":profile,"candidate_count":n,"actual_native_request_sha256":request.hex(),"actual_native_v2_digest":final.hex(),"original_v2_digest":r["evaluation_digest"]})
    report={"schema":"hepta.hia.experimental.ndu-q32-owned-full-digest.v1","authority":"DENY_ALL","status":"completed",
        "complete_original_raw_v2_equal":len(observations),"actual_native_calls":counts,"owner_core_sha256":p.sha256,"owner_object_sha256":img.sha256,
        "original_identity":original["original_identity"],"original_binary_sha256":original["binary_sha256"],
        "original_build_receipt_sha256":original["build_receipt_sha256"],"observations":observations,"wall_ns":time.monotonic_ns()-start}
    save("report.json",report);print(json.dumps(report,indent=2,sort_keys=True))
if __name__=="__main__":main()
