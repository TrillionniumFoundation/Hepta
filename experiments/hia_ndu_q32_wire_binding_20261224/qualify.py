"""Strict native JSON decode + raw original wire binding + native v2 digest."""
from pathlib import Path
import argparse,ctypes,hashlib,importlib.util,json,struct,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
def load_module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
ev=load_module("previous_evaluation",HERE.parent/"hia_ndu_q32_evaluation_digest_20261224/qualify.py")
rank=ev.rank_mod;receipt=ev.receipt_mod
from hepta.hia_agent_runner import _sealed_native_functions,run_native_batch,run_reference_batch
from hepta.hia_agent_buffers import buffer_observation
from hepta.hia_json_decode_native import arena_sizes
from hepta.hia_json_preflight_native import scratch_sizes
Q=1<<32;L=1_000_000*Q;M=(1<<64)-1;S=(1<<63)-1
ERR=4294967000
E={n:ERR+i for i,n in enumerate(("ARENA","SHAPE","SCHEMA","UNITS","ID","DIGEST","GENERATION","EXTENT","DUPLICATE","COST","ABSTAIN","HORIZON","BOUNDS","EVENT_DUPLICATE","DISCOUNT","MISSING_ABSTAIN"),1)}
RESOURCES=("nanoseconds","microseconds","bytes","modeled-work")
def require(x,msg):
    if not x:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(req):return json.dumps(req,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
def clone(x):return json.loads(json.dumps(x))
def own(fn,types,args):
    guard=b"\xbc"*32;buffers=[];physical=[]
    for t,x in zip(types,args,strict=True):
        if t in ("readbuf","mutbuf"):
            b=ctypes.create_string_buffer(guard+x+guard,len(x)+64);buffers.append((t,x,b));physical.extend((ctypes.addressof(b)+32,len(x)))
        else:physical.append(x)
    packed=int(fn(*physical));require(packed>>32==0,("native ABI",packed))
    ret=[]
    for t,x,b in buffers:
        require(b.raw[:32]==guard and b.raw[-32:]==guard,"guard bytes changed")
        raw=b.raw[32:-32]
        if t=="readbuf":require(raw==x,"immutable input changed")
        else:ret.append(raw)
    return packed&0xffffffff,ret
def cases():
    out=[];allrows=ev.cases();good=[x for x in allrows if x["error"] is None]
    for x in good:
        out.append({"id":x["id"],"wire_hex":canonical(x["request"]).hex(),"expected":"accepted"})
    max512=next(x for x in receipt.cases() if x["id"]=="horizon-512")
    out.append({"id":"horizon-512","wire_hex":canonical(max512["request"]).hex(),"expected":"accepted"})
    sample=next(x["request"] for x in good if x["id"]=="positive-tie")
    sample_wire=canonical(sample)
    for name,w in (("raw-whitespace",json.dumps(sample,indent=2,ensure_ascii=True).encode()),
       ("raw-reordered",json.dumps(sample,sort_keys=False,separators=(",",":")).encode()),
       ("raw-escaped-key",sample_wire.replace(b'"generation"',b'"gener\\u0061tion"')),
       ("raw-escaped-id",sample_wire.replace(b'"abstain"',b'"abst\\u0061in"'))):
        require(w!=sample_wire,"noncanonical wire fixture")
        out.append({"id":name,"wire_hex":w.hex(),"expected":"accepted"})
    def mutate(name,fn,stage,code,error):
        req=clone(sample);fn(req);out.append({"id":name,"wire_hex":canonical(req).hex(),"expected":stage,"code":code,"error":error})
    def raw(name,w,stage,code,error):out.append({"id":name,"wire_hex":w.hex(),"expected":stage,"code":code,"error":error})
    mutate("unknown-top",lambda r:r.update(extra=1),"shape",E["SHAPE"],"unknown field")
    mutate("unknown-candidate",lambda r:r["candidates"][0].update(extra=1),"shape",E["SHAPE"],"unknown field")
    mutate("unknown-event",lambda r:r["candidates"][0]["events"][0].update(extra=1),"shape",E["SHAPE"],"unknown field")
    mutate("missing-field",lambda r:r.pop("generation"),"shape",E["SHAPE"],"missing field")
    mutate("wrong-bool-type",lambda r:r["candidates"][0].update(verified=1),"shape",E["SHAPE"],"invalid type")
    mutate("wrong-event-array",lambda r:r["candidates"][0].update(events={}),"shape",E["SHAPE"],"invalid type")
    mutate("later-shape-before-header",lambda r:(r.update(schema="bad"),r["candidates"][-1].update(verified="yes")),"shape",E["SHAPE"],"invalid type")
    mutate("signed-overflow",lambda r:r.update(resource_budget_q32=1<<63),"shape",E["SHAPE"],"invalid value")
    mutate("unsigned-overflow",lambda r:r.update(generation=1<<64),"shape",E["SHAPE"],"invalid type")
    raw("negative-zero-signed",sample_wire.replace(b'"resource_budget_q32":1',b'"resource_budget_q32":-0'),"shape",E["SHAPE"],"invalid type")
    raw("negative-zero-unsigned",sample_wire.replace(b'"generation":1',b'"generation":-0'),"shape",E["SHAPE"],"invalid type")
    raw("decimal-integer",sample_wire.replace(b'"generation":1',b'"generation":1.0'),"decoder",None,"invalid type")
    raw("exponent-integer",sample_wire.replace(b'"generation":1',b'"generation":1e0'),"decoder",None,"invalid type")
    raw("duplicate-key",sample_wire.replace(b'"generation":1',b'"generation":1,"generation":1'),"decoder",0xfffffffc,"duplicate field")
    raw("duplicate-decoded-key",sample_wire.replace(b'"generation":1',b'"generation":1,"gener\\u0061tion":1'),"decoder",0xfffffffc,"duplicate field")
    raw("invalid-surrogate",sample_wire.replace(b'"abstain"',b'"\\ud800"'),"decoder",0xffffffff,"hex escape")
    raw("truncated-wire",sample_wire[:-2],"decoder",0xffffffff,"EOF")
    raw("trailing-wire",sample_wire+b" x","decoder",0xffffffff,"trailing")
    mutate("schema-before-budget",lambda r:r.update(schema="bad",resource_budget_q32=-1),"header",E["SCHEMA"],"unsupported schema")
    mutate("empty-candidates-before-budget",lambda r:r.update(candidates=[],resource_budget_q32=-1),"header",E["SCHEMA"],"candidate count")
    mutate("invalid-risk-before-id",lambda r:r.update(risk_ceiling_q32=Q+1,utility_unit="!"),"header",E["UNITS"],"invalid budget")
    mutate("invalid-budget-before-digest",lambda r:r.update(resource_budget_q32=-1,objective_digest="0"*64),"header",E["UNITS"],"invalid budget")
    mutate("invalid-resource-unit",lambda r:r.update(resource_unit="dollars"),"header",E["UNITS"],"invalid budget")
    mutate("invalid-utility-id",lambda r:r.update(utility_unit="!"),"header",E["ID"],"invalid")
    mutate("zero-objective-before-generation",lambda r:r.update(objective_digest="0"*64,generation=0),"header",E["DIGEST"],"zero digest")
    mutate("uppercase-digest",lambda r:r.update(snapshot_digest="A"*64),"header",E["DIGEST"],"lowercase hex")
    mutate("zero-generation",lambda r:r.update(generation=0),"header",E["GENERATION"],"monotonic identity")
    mutate("candidate-id-before-cost",lambda r:r["candidates"][0].update(id="!",resource_cost_q32=-1),"candidate",E["ID"],"invalid")
    mutate("candidate-cost-before-digest",lambda r:r["candidates"][0].update(resource_cost_q32=-1,verification_digest="0"*64),"candidate",E["COST"],"invalid candidate cost")
    mutate("duplicate-id-before-cost",lambda r:r["candidates"][1].update(id=r["candidates"][0]["id"],resource_cost_q32=-1),"candidate",E["DUPLICATE"],"duplicate candidate")
    mutate("candidate-risk",lambda r:r["candidates"][0].update(risk_q32=-1),"candidate",E["COST"],"invalid candidate cost")
    mutate("candidate-uncertainty",lambda r:r["candidates"][0].update(uncertainty_q32=Q+1),"candidate",E["COST"],"invalid candidate cost")
    mutate("candidate-digest",lambda r:r["candidates"][0].update(support_digest="0"*64),"candidate",E["DIGEST"],"zero digest")
    mutate("abstain-before-event-digest",lambda r:next(x for x in r["candidates"] if x["id"]=="abstain")["events"][0].update(instant_q32=1,event_digest="0"*64),"candidate",E["ABSTAIN"],"abstain must be")
    mutate("zero-event-digest",lambda r:r["candidates"][0]["events"][0].update(event_digest="0"*64),"candidate",E["DIGEST"],"zero digest")
    mutate("empty-horizon",lambda r:r["candidates"][0].update(events=[]),"candidate",E["HORIZON"],"Horizon")
    mutate("terminal-before-discount",lambda r:(r["candidates"][0].update(terminal_q32=L+1),r["candidates"][0]["events"][0].update(discount_q32=-1)),"candidate",E["BOUNDS"],"InvalidBounds")
    mutate("discount-before-instant",lambda r:r["candidates"][0]["events"][0].update(discount_q32=-1,instant_q32=L+1),"candidate",E["DISCOUNT"],"InvalidDiscount")
    def duplicate(r):
        c=r["candidates"][0];e=clone(c["events"][0]);e["discount_q32"]=-1;c["events"].append(e)
    mutate("event-duplicate-before-discount",duplicate,"candidate",E["EVENT_DUPLICATE"],"DuplicateEvent")
    def project_then_later(r):
        c=r["candidates"][0];c["terminal_q32"]=L;c["events"][0].update(instant_q32=L,discount_q32=Q)
        r["candidates"][1].update(resource_cost_q32=-1)
    mutate("projection-before-later-candidate",project_then_later,"numeric",4,"projected utility")
    mutate("missing-abstain",lambda r:r.update(candidates=[x for x in r["candidates"] if x["id"]!="abstain"]),"finish",E["MISSING_ABSTAIN"],"must contain abstain")
    # Original 1 MiB wire allowance remains larger than this explicit Direct arena lane.
    out.append({"id":"larger-original-valid-wire","wire_hex":(b" "*(131073-len(sample_wire))+sample_wire).hex(),"expected":"outside-profile"})
    return out
def header_materialize(raw):
    n,gen,cap,budget=struct.unpack_from("<4Q",raw)
    k=struct.unpack_from("<Q",raw,96)[0]
    return {"schema":"hepta.hia.ndu.request.v1","objective_digest":raw[32:64].hex(),"snapshot_digest":raw[64:96].hex(),
       "generation":gen,"risk_ceiling_q32":cap,"resource_budget_q32":budget,"utility_unit":raw[104:104+k].decode("ascii"),
       "resource_unit":RESOURCES[struct.unpack_from("<Q",raw,232)[0]],"risk_unit":"probability","candidates":[]},n
def candidate_materialize(raw):
    k=struct.unpack_from("<Q",raw)[0];ver=struct.unpack_from("<Q",raw,136)[0]
    cost,risk,unc,terminal,n=struct.unpack_from("<qqqqQ",raw,208);events=[]
    for i in range(n):
        p=248+80*i;instant,discount=struct.unpack_from("<qq",raw,p+64)
        events.append({"event_digest":raw[p:p+32].hex(),"preference_digest":raw[p+32:p+64].hex(),"instant_q32":instant,"discount_q32":discount})
    return {"id":raw[8:8+k].decode("ascii"),"verified":bool(ver),"verification_digest":raw[144:176].hex(),"support_digest":raw[176:208].hex(),
       "resource_cost_q32":cost,"risk_q32":risk,"uncertainty_q32":unc,"terminal_q32":terminal,"events":events}
def binder_case(name,types,args,code,outputs):
    obs=[];m=0
    for i,(t,x) in enumerate(zip(types,args,strict=True)):
        if t=="readbuf":obs.append(buffer_observation(i,t,x))
        elif t=="mutbuf":obs.append(buffer_observation(i,t,outputs[m]));m+=1
    return {"function":name,"arguments":[{"bytes_hex":x.hex()} if t in ("readbuf","mutbuf") else x for t,x in zip(types,args,strict=True)],
            "expected":{"status":"returned","values":[code],"buffers":obs}}
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ("oracle-hepta-root","identity","output"):ap.add_argument("--"+n,required=True,type=Path)
    a=ap.parse_args();out=a.output.resolve();out.mkdir(exist_ok=False,parents=True)
    def save(n,x):(out/n).write_text(json.dumps(x,indent=2,sort_keys=True)+"\n")
    start=time.monotonic_ns();rows=cases();save("original-raw-requests.json",rows)
    subprocess.run([sys.executable,"-B",str(HERE/"original_raw_oracle.py"),"--oracle-hepta-root",str(a.oracle_hepta_root.resolve()),
      "--identity",str(a.identity.resolve()),"--cases",str(out/"original-raw-requests.json"),"--output",str(out/"original-raw-responses.json")],check=True,timeout=120)
    original=json.loads((out/"original-raw-responses.json").read_bytes())
    def build(path,params,name,extent=1<<20):return ev.build(path,params,name,out,extent)
    decoder,dd,dm,ds,di=build(ROOT/"examples/hia_bootstrap/json_decode.hepta",{"f0":["readbuf","mutbuf","mutbuf"]},"decode")
    canon,cd,cm,cs,ci=build(ROOT/"examples/hia_bootstrap/json_canonical.hepta",{"f0":["readbuf","mutbuf","mutbuf"]},"canonical")
    binder,bd,bm,bs,bi=build(HERE/"q32_wire_binding.hepta",{"wire_shape":["readbuf","readbuf"],"header_project":["readbuf","readbuf","mutbuf"],
      "candidate_project":["readbuf","readbuf","mutbuf","u64"],"finish_candidates":["readbuf","readbuf"]},"binder")
    _,pd,pm,ps,pi=build(HERE.parent/"hia_ndu_q32_numeric_path_20261224/q32_path.hepta",{"q32_numeric_path":["readbuf","mutbuf"]},"path",16384)
    _,rd,rm,rs,ri=build(HERE.parent/"hia_ndu_q32_rank_20261224/q32_rank.hepta",{"q32_rank":["readbuf","mutbuf"],"q32_abstain_path":["readbuf"]},"rank",16384)
    _,red,rem,res,rei=build(HERE.parent/"hia_ndu_q32_receipt_20261224/q32_receipt_frame.hepta",{"q32_receipt_frame":["readbuf","mutbuf"]},"receipt",65536)
    _,hd,hm,hs,hi=build(ROOT/"examples/hia_bootstrap/sha256.hepta",{"f0":["readbuf","mutbuf","mutbuf"]},"sha")
    _,ed,em,es,ei=build(HERE.parent/"hia_ndu_q32_evaluation_digest_20261224/q32_evaluation_digest.hepta",
       {"bound_frame":["readbuf","mutbuf"],"contribution_frame":["readbuf","mutbuf"],"eval_frame":["readbuf","readbuf","readbuf","mutbuf"],
        "evaluation_v2_frame":["readbuf","mutbuf"],"policy_frame":["mutbuf"],"profile_frame":["readbuf","mutbuf"]},"evaluation",131072)
    from contextlib import ExitStack
    observations=[];controls=[];counts={"decoder":0,"canonicalizer":0,"shape":0,"header":0,"candidate":0,"finish":0,"numeric":0,
        "sha":0,"rank":0,"receipt":0,"evaluation_frames":0,"no_write_refusals":0};accepted=0;refused=0;outside=0;max_wire=0;max_arena=0
    with ExitStack() as stack:
        dec,can,bsf,path,ran,rec,hashf,evalf=[stack.enter_context(_sealed_native_functions(data,sigs)) for data,sigs in ((dd,ds),(cd,cs),(bd,bs),(pd,ps),(rd,rs),(red,res),(hd,hs),(ed,es))]
        def bcall(name,args,keep=False):
            ts=bs[name]["params"];code,b=own(bsf[name],ts,args)
            if code>=ERR:
                for i,t in enumerate(ts):
                    if t=="mutbuf":
                        require(b[0]==args[i],"native wire binder refusal wrote bytes");counts["no_write_refusals"]+=1
            if keep or code>=ERR:controls.append(binder_case(name,ts,args,code,b))
            return code,b
        def native_sha(x):
            code,b=own(hashf["f0"],hs["f0"]["params"],[x,b"\xa5"*32,b"\x5a"*1088]);counts["sha"]+=1
            require(code==32 and b[0]==hashlib.sha256(x).digest(),"actual SHA raw bytes")
            return b[0]
        def eval_frame(name,inputs,expected):
            code,b=own(evalf[name],es[name]["params"],inputs+[b"\xa5"*len(expected)]);counts["evaluation_frames"]+=1
            require(code==0 and b==[expected],("native eval stage",name,code));return b[0]
        def evaluate(req,wire,values,original_resp):
            # The only source of selected typed fields is native header/
            # candidate output, never json.loads of the raw request.
            obj=bytes.fromhex(req["objective_digest"]);snapshot=bytes.fromhex(req["snapshot_digest"])
            reqdig=native_sha(wire);require(reqdig.hex()==original_resp["request_digest"],"original raw input digest")
            udig=native_sha(ev.units(req));axisdig=native_sha(b"utility.net/risk.tail/resource.optimization.v1")
            profile=native_sha(eval_frame("profile_frame",[axisdig+udig+ev.words(req["risk_ceiling_q32"],req["resource_budget_q32"])],ev.expected_profile(req,axisdig,udig)))
            policy=native_sha(eval_frame("policy_frame",[],ev.expected_policy()))
            require(profile.hex()==original_resp["utility_profile_digest"] and policy.hex()==original_resp["evaluation_policy_digest"],"original profile/policy")
            ids=sorted(c["id"] for c in req["candidates"]);byid={c["id"]:c for c in req["candidates"]}
            rows=[];rankfields=[];supports={};v0={}
            for name in ids:
                c=byid[name];vals=values[name];v0[name]=vals[0]
                ctx=obj+native_sha(snapshot+name.encode())+native_sha(b"hia.ndu.discounted-path.q32.v1")+udig+bytes.fromhex(c["support_digest"])
                raw=receipt.receipt_input(ctx,c,vals,"little");expected=b"hepta.ndu.recursive-utility.scalar.q32.v1"+receipt.receipt_input(ctx,c,vals,"big")
                code,b=own(rec["q32_receipt_frame"],res["q32_receipt_frame"]["params"],[raw,b"\xa5"*len(expected)]);counts["receipt"]+=1
                require(code==0 and b==[expected],"native complete original receipt frame")
                recursive=native_sha(b[0]);real=next(q for q in original_resp["paths"] if q["id"]==name)
                require(vals==real["values_q32"] and recursive.hex()==real["recursive_evidence_digest"],"original path receipt")
                br=reqdig+snapshot+bytes.fromhex(c["verification_digest"])+bytes.fromhex(c["support_digest"])+recursive
                bound=native_sha(eval_frame("bound_frame",[br],b"hia.ndu.compiler-candidate.v1\0"+br))
                cin=obj+ev.le(req["generation"])+ev.row(c,vals[0],bound)
                ce=b"hepta.ndu.contribution.v1"+ev.idb(name)+ev.idb("hia.compiler")+obj+ev.be(req["generation"])+bytes([int(not c["verified"])])+ev.axes(c,vals[0])+bound
                support=native_sha(native_sha(eval_frame("contribution_frame",[cin],ce)));supports[name]=support
                rows.append(ev.row(c,vals[0],support));rankfields.extend((vals[0],int(c["verified"]),c["risk_q32"],c["resource_cost_q32"],c["uncertainty_q32"]))
                if name=="abstain":
                    code,_=own(ran["q32_abstain_path"],rs["q32_abstain_path"]["params"],[receipt.path_input(c)]);require(code==0,"native abstain guard")
            rank_input=ev.words(len(ids),ids.index("abstain"),req["risk_ceiling_q32"],req["resource_budget_q32"],*rankfields)
            want=rank.projection_to_rank(original_resp,ids)
            code,rankout=own(ran["q32_rank"],rs["q32_rank"]["params"],[rank_input,b"\xa5"*len(want)]);counts["rank"]+=1
            require(code==0 and rankout==[want],"native rank original decision");rout=rankout[0];disp=struct.unpack_from("<Q",rout)[0]
            def crec(n):return ev.idb(n)+ev.axes(byid[n],v0[n])+supports[n]+b"\0"
            r=original_resp
            want=(b"hepta.ndu.evaluation.v1"+obj+profile+b"\0"+ev.be(req["generation"])+bytes([rank.DISPOSITIONS.index(r["disposition"])])+
              ev.p32(len(r["evaluated_candidate_ids"]))+b"".join(crec(n) for n in r["evaluated_candidate_ids"])+ev.p32(len(r["rejected"]))+
              b"".join(ev.idb(x["id"])+ev.p32(len(x["reasons"]))+bytes(rank.REASONS.index(t) for t in x["reasons"]) for x in r["rejected"])+
              ev.p32(len(r["pareto_candidate_ids"]))+b"".join(crec(n) for n in r["pareto_candidate_ids"])+
              (b"\0" if r["advisory_candidate_id"] is None else b"\1"+ev.idb(r["advisory_candidate_id"])))
            base=native_sha(eval_frame("eval_frame",[obj+profile+ev.le(req["generation"])+b"".join(rows),rank_input,rout],want))
            final=native_sha(eval_frame("evaluation_v2_frame",[base+policy+ev.le(disp)],b"hepta.ndu.evaluation.v2"+base+policy+bytes([disp])))
            require(final.hex()==r["evaluation_digest"],"complete raw-wire native/Rust evaluation digest")
            return final.hex(),reqdig.hex()
        for c,r in zip(rows,original["rows"],strict=True):
            require(c["id"]==r["id"],"original raw ordering");wire=bytes.fromhex(c["wire_hex"]);stage=c["expected"];code=None;where=None
            if stage=="outside-profile":
                require(len(wire)>131072 and r["status"]=="returned","true original accepted outside Direct arena limit");outside+=1
                observations.append({"id":c["id"],"raw_wire_bytes":len(wire),"result":"outside-explicit-profile","original":"accepted"});continue
            if stage=="accepted":require(r["status"]=="returned",(c["id"],r))
            else:
                require(r["status"]=="refused" and c["error"].lower() in r["error"].lower(),(c["id"],r,c["error"]))
            size,work=arena_sizes(len(wire),8192,16);require(max(size,work)<=(1<<20) and len(wire)<=131072,"explicit arena loan scope")
            w=bytearray(work);struct.pack_into("<QQ",w,48,8192,16)
            code,buf=own(dec["f0"],ds["f0"]["params"],[wire,bytes(size),bytes(w)]);counts["decoder"]+=1
            if code>=0xfffffffc:where="decoder"
            else:
                require(64<=code<=size,"decoder actual used extent");arena=buf[0][:code]
                max_wire=max(max_wire,len(wire));max_arena=max(max_arena,len(arena))
                keep=len(wire)<6000 or c["id"] in ("horizon-512","max-count-long-tie")
                code,_=bcall("wire_shape",[wire,arena],keep);counts["shape"]+=1
                if code:where="shape"
                else:
                    code,bh=bcall("header_project",[wire,arena,b"\xa5"*240],keep);counts["header"]+=1
                    if code>=ERR:where="header"
                    else:
                        require(code==240,"actual native header exact extent");req,n=header_materialize(bh[0]);values={}
                        for ordinal in range(n):
                            keepcand=(len(wire)<6000 and ordinal==0) or (c["id"] in ("horizon-512","max-count-long-tie") and ordinal in (0,n-1))
                            code,b=bcall("candidate_project",[wire,arena,b"\xa5"*41208,ordinal],keepcand);counts["candidate"]+=1
                            if code>=ERR:where="candidate";break
                            require(248<=code<=41208 and b[0][code:]==b"\xa5"*(41208-code),"native candidate exact written extent")
                            candidate=candidate_materialize(b[0][:code]);req["candidates"].append(candidate)
                            pathraw=receipt.path_input(candidate)
                            code,b=own(path["q32_numeric_path"],ps["q32_numeric_path"]["params"],[pathraw,b"\xa5"*8*(len(candidate["events"])+1)]);counts["numeric"]+=1
                            if code:where="numeric";break
                            values[candidate["id"]]=list(struct.unpack("<"+"q"*(len(candidate["events"])+1),b[0]))
                        if where is None:
                            code,_=bcall("finish_candidates",[wire,arena],keep);counts["finish"]+=1
                            if code:where="finish"
            if stage!="accepted":
                require(where==stage and (c.get("code") is None or code==c["code"]),(c["id"],where,code,stage,c.get("code"),r))
                refused+=1;observations.append({"id":c["id"],"stage":where,"native_status":code,"original_error":r["error"]});continue
            require(where is None and code==0,(c["id"],where,code))
            # Python raw decoding is strictly an independent comparison arm.
            independent=json.loads(wire);require(req==independent,"complete native typed projection differs from independent decoder")
            max_wire=max(max_wire,len(wire))
            keys,_=scratch_sizes(len(wire),8192,16);outsize=max(len(wire),keys)
            workspace=bytearray(size);struct.pack_into("<QQ",workspace,48,8192,16)
            ccode,cb=own(can["f0"],cs["f0"]["params"],[wire,bytes(outsize),bytes(workspace)]);counts["canonicalizer"]+=1
            require(0<ccode<=len(wire) and cb[0][:ccode]==canonical(independent),"native canonical wire comparison")
            final,rawsha=evaluate(req,wire,values,r["response"]);accepted+=1
            observations.append({"id":c["id"],"raw_wire_bytes":len(wire),"native_arena_bytes":len(arena),"native_candidates":n,
               "native_raw_request_sha256":rawsha,"native_canonical_sha256":sha(cb[0][:ccode]),"canonical_wire_differs":cb[0][:ccode]!=wire,
               "actual_native_v2_digest":final,"original_rust_v2_digest":r["response"]["evaluation_digest"]})
    save("native-wire-observations.json",observations);save("binder-cases.json",controls)
    # Distinct actual native and VM observations of bounded representative
    # binder cases. Max original accepted direct arena cases also ran through
    # the actual guarded composition, never just source checks.
    def verify(kind,items,fn):
        total=0
        for i in range(0,len(items),8):
            segment=items[i:i+8];r=fn(segment)
            require(r["status"]=="returned" and r["termination_confirmed"] and r["report"]["complete"],(kind,i,r["status"]))
            for actual,expected in zip(r["report"]["observations"],segment,strict=True):
                require(not actual.get("mismatch",False) and {k:actual[k] for k in expected["expected"]}==expected["expected"],(kind,i,expected["function"]))
            save(kind+"-"+str(i)+".json",r);total+=len(segment)
        return total
    npass=verify("native-binder",controls,lambda x:run_native_batch(bd,bs,x,timeout_ms=60000,memory_bytes=512*1024*1024,foreign_buffer_exports=bm))
    vm_cases=[x for x in controls if len(x["arguments"][0]["bytes_hex"])<12000]
    vpass=verify("vm-binder",vm_cases,lambda x:run_reference_batch(binder,x,timeout_ms=60000,memory_bytes=512*1024*1024,foreign_buffer_exports=bm))
    report={"schema":"hepta.hia.experimental.ndu-q32-wire-binding.v1","status":"completed","authority":"DENY_ALL","original_raw_accepted":accepted,
      "original_raw_refused":refused,"original_accepted_outside_explicit_direct_arena_profile":outside,"actual_native_calls":counts,
      "native_disposable_binder_cases":npass,"vm_binder_cases":vpass,"genuine_original_raw_final_v2_digests_equal":accepted,
      "maximum_accepted_wire_bytes":max_wire,"maximum_observed_native_arena_bytes":max_arena,"profile_wire_cap":131072,"profile_nodes_cap":8192,"profile_depth_cap":16,
      "original_identity":original["original_identity"],"original_binary_sha256":original["binary_sha256"],"original_build_receipt_sha256":original["build_receipt_sha256"],
      "decoder":di,"canonicalizer":ci,"binder":bi,"previous_path":pi,"previous_rank":ri,"previous_receipt":rei,"previous_evaluation":ei,"existing_sha":hi,
      "scope":"same-owner native integer JSON arena and exact original typed request projection; raw request hash not canonicalized; finite original one-organ actual native final digest. No complete 1MiB arena coverage, response wire/native production owner or auth claim.",
      "wall_ns":time.monotonic_ns()-start}
    save("report.json",report);print(json.dumps(report,indent=2,sort_keys=True))
if __name__=="__main__":main()
