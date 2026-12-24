"""Actual independently emitted typed hosted Direct module linkage and raw response tests."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,struct,sys,time,subprocess
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
PREV=HERE.parent/"hia_ndu_q32_final_response_owner_20261224";sys.path.insert(0,str(PREV))
sp=importlib.util.spec_from_file_location("final_owner_test",PREV/"qualify.py");q=importlib.util.module_from_spec(sp);sp.loader.exec_module(q)
from modules import emit,link,manifest,SelectedModules,parse_object,audit_linked,wire,sha,require,partition,bind_partition,PUBLIC
from selection import signatures
from hepta.hia_agent_runner import run_native_batch
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("oracle-hepta-root","identity","cases","output"):ap.add_argument("--"+name,type=Path,required=True)
    ap.add_argument("--hcl2-literal-split",action="store_true");a=ap.parse_args();out=a.output.resolve();out.mkdir(exist_ok=False,parents=True)
    def save(n,x):(out/n).write_text(json.dumps(x,indent=2,sort_keys=True)+"\n")
    start=time.monotonic_ns();source=(PREV/"q32_final_response_owner.hepta").read_bytes()
    if a.hcl2_literal_split:
        from split_literal import split
        source,_,split_proof=split(source);save("literal-split-proof.json",split_proof)
    p,objects,receipt,modules=emit(source)
    for m in modules:(out/(m["module"]+".source.json")).write_bytes(wire(m))
    data,link_observation=link(objects,out)
    manifest_raw=manifest(source,receipt,data);(out/"selected-module-set.json").write_bytes(manifest_raw)
    selected=SelectedModules(manifest_raw,sha(manifest_raw),source,objects,data)
    save("module-emission.json",receipt);save("link-observation.json",link_observation)
    negatives=[]
    def refuse(label,fn):
        try:fn()
        except (ValueError,RuntimeError) as error:negatives.append({"id":label,"reason":str(error).replace(str(out),"<local-fixture>")[:400]})
        else:raise RuntimeError("accepted mutation "+label)
    bins=[[f["name"] for f in m["functions"]] for m in modules]
    missing=[c[:] for c in bins];missing[0].pop()
    refuse("missing-source-function",lambda:bind_partition(p,missing))
    dup=[c[:] for c in bins];dup[1].append(dup[0][0])
    refuse("duplicated-source-function",lambda:bind_partition(p,dup))
    # Move exact q32_step, a multi-result helper, into the last module while leaving callers.
    bad=[c[:] for c in bins];owner=next(i for i,c in enumerate(bad) if "q32_step" in c);bad[owner].remove("q32_step");bad[-1].append("q32_step")
    refuse("multi-result-cross-module",lambda:bind_partition(p,bad))
    # Real linker controls use the original -z defs path; no synthetic object substitution.
    refuse("actual-missing-module-link",lambda:link(objects[1:],out,name="missing-module.so"))
    refuse("actual-duplicate-module-link",lambda:link(objects+(objects[1],),out,name="duplicate-module.so"))
    # Change the actual first typed undefined symbol byte in an independently emitted object.
    victim=next(i for i,m in enumerate(modules) if m["imports"])
    imp=modules[victim]["imports"][0]["symbol"].encode("ascii")
    raw=objects[victim];require(raw.count(imp)==1,"single exact typed string table entry")
    replacement=imp[:-1]+(b"0" if imp[-1:]!=b"0" else b"1")
    changed=raw.replace(imp,replacement,1);damaged=list(objects);damaged[victim]=changed;damaged=tuple(damaged)
    refuse("actual-mismatched-typed-import-link",lambda:link(damaged,out,name="wrong-typed-import.so"))
    refuse("selected-object-tamper",lambda:SelectedModules(manifest_raw,sha(manifest_raw),source,damaged,data))
    refuse("selected-object-order",lambda:SelectedModules(manifest_raw,sha(manifest_raw),source,tuple(reversed(objects)),data))
    refuse("selected-linked-tamper",lambda:SelectedModules(manifest_raw,sha(manifest_raw),source,objects,data[:-1]+bytes([data[-1]^1])))
    refuse("selected-manifest-tamper",lambda:SelectedModules(manifest_raw,"0"*64,source,objects,data))
    # Actual linked call displacement mutation, with an otherwise exact new
    # manifest digest, must still be rejected by the independent address audit.
    parsed=[parse_object(x) for x in objects]
    victim_name=None;relative=None
    for obj in parsed:
        for name_,f in obj.definitions.items():
            candidates=[offset-f["offset"] for offset,target in obj.relocs if f["offset"]<=offset<f["offset"]+f["size"] and target.startswith("__hia_expmod_")]
            if candidates:victim_name=name_;relative=candidates[0];break
        if victim_name:break
    require(victim_name is not None,"actual linked internal call mutation seed")
    # Locate exact linked function file extent independently from actual symtab.
    shoff=struct.unpack_from("<Q",data,40)[0];shnum=struct.unpack_from("<H",data,60)[0]
    sections=[struct.unpack_from("<IIQQQQIIQQ",data,shoff+64*i) for i in range(shnum)]
    symtab=next(s for s in sections if s[1]==2);strtab=sections[symtab[6]];strings=data[strtab[4]:strtab[4]+strtab[5]]
    offset=None
    for i in range(symtab[5]//24):
        no,info,vis,sh,value,size=struct.unpack_from("<IBBHQQ",data,symtab[4]+24*i)
        end=strings.find(b"\0",no);n=strings[no:end].decode("ascii")
        if n==victim_name:offset=sections[sh][4]+value-sections[sh][3]+relative;break
    require(offset is not None and data[offset-1]==0xe8,"actual linked rel32 mutation")
    malformed=data[:offset]+bytes([data[offset]^1])+data[offset+1:]
    changed_manifest=manifest(source,receipt,malformed)
    refuse("actual-linked-call-target-tamper-with-matching-manifest",lambda:SelectedModules(changed_manifest,sha(changed_manifest),source,objects,malformed))
    # Actual old G3 workspace admission refuses exact modern owned/i64 program,
    # rather than any invented native qualification.
    from experiments.hia_word64_consumers.word64_workspace_protocol import capture_workspace
    workspace={"schema":"hepta.hia.core-workspace.v1","entry":modules[-1]["module"],"modules":[{"core":{"schema":"hepta.hia.program.v9","module":m["module"],"functions":m["functions"]},"imports":[{"alias":i["name"],"module":i["module"],"symbol":i["name"]} for i in m["imports"]],"exports":[i["name"] for i in m["exports"]]+([PUBLIC[0]] if PUBLIC[0] in m["public"] else [])} for m in modules]}
    refuse("unchanged-g3-word64-admission",lambda:capture_workspace(wire(workspace),entry=PUBLIC[0]))
    # Actual corrected original is independent from both module build and selected path.
    rows=json.loads(a.cases.read_bytes());save("original-raw-cases.json",rows)
    subprocess.run([sys.executable,"-B",str(HERE.parent/"hia_ndu_q32_wire_binding_20261224/original_raw_oracle.py"),"--oracle-hepta-root",str(a.oracle_hepta_root.resolve()),"--identity",str(a.identity.resolve()),"--cases",str(out/"original-raw-cases.json"),"--output",str(out/"original-raw-responses.json")],check=True,timeout=120)
    original=json.loads((out/"original-raw-responses.json").read_bytes())
    native=good=refused=outside=abi_refused=0;observations=[];controls=[];sample=None
    binding=selected.binding
    with selected.native() as invoke:
        for c,z in zip(rows,original["rows"],strict=True):
            require(c["id"]==z["id"],"exact raw case order")
            raw=bytes.fromhex(c["wire_hex"]);profile=c["profile"];name=q.PROFILE_NAMES[profile];decode=q.own.CAPS[profile][3];stage=c["expected"];init=b"\xa5"*q.OUT
            if stage=="over-foreign-cap":
                abi,code,b=invoke(name,raw,init,decode,q.BUDGET);native+=1
                require(z["status"]=="refused" and abi==1 and b==init,"actual foreign cap refusal")
                abi_refused+=1;observations.append({"id":c["id"],"native_abi":abi,"original_error":z["error"]});continue
            if stage=="outside-profile":require(z["status"]=="returned","bounded only");want=q.own.SCOPE;exp=init;outside+=1
            elif z["status"]=="returned":
                require(stage=="accepted","unexpected original acceptance")
                payload=q.expected(z["response"],binding);want=len(payload);exp=payload+init[want:];good+=1
            else:
                require(z["status"]=="refused","genuine original refusal")
                if c["id"].startswith("measured_usage_"):
                    require(not c["id"].startswith("measured_usage_bounded_model_"),"bounded model refusal")
                    want=4294967011 if "abstain must be" in z["error"] else 4294967010
                else:
                    require(stage!="accepted" and c["error"].lower() in z["error"].lower(),(c["id"],stage,z["error"]))
                    want=c.get("code")
                    if stage=="decoder" and want is None:want=0xffffffff
                    if stage=="numeric":want=4294966940+want
                    require(want is not None,"refusal status")
                exp=init;refused+=1
            abi,code,b=invoke(name,raw,init,decode,q.BUDGET);native+=1
            require(abi==0 and code==want and b==exp,(c["id"],abi,code,want,sha(b),sha(exp)))
            ob={"id":c["id"],"profile":profile,"wire_bytes":len(raw),"actual_return":code,"original_status":z["status"],"exact_output":True}
            if z["status"]=="returned" and stage=="accepted":
                r=z["response"];resp=b[:want]
                ob.update(output_bytes=want,output_sha256=sha(resp),all_original_semantic_fields_exact=True,actual_original_evaluation_v2=r["evaluation_digest"],disposition=r["disposition"],advisory_candidate_id=r["advisory_candidate_id"],pareto_candidate_ids=r["pareto_candidate_ids"],identity=json.loads(resp)["identity"])
                if c["id"]=="positive-tie":sample=(name,raw,decode,resp)
                if c["id"].startswith("measured_usage_bounded_model_"):(out/(c["id"]+"-native.json")).write_bytes(resp)
            else:ob.update(no_write=True,original_error=z.get("error"),stage=stage)
            observations.append(ob)
            if c["id"] in ("only-abstain","positive-tie","projection-before-later-candidate","missing-abstain","evaluation-generation-u64-max") or c["id"].startswith("measured_usage_"):
                small=b"\xa5"*(want if want<=q.OUT else 240);controls.append(q.record(name,raw,small,binding,decode,q.BUDGET,want,exp[:len(small)]))
        require(sample is not None,"actual tie sample")
        name,raw,decode,payload=sample
        for label,size,db,budget,want in (("short-output",len(payload)-1,decode,q.BUDGET,4294966972),("zero-output",0,decode,q.BUDGET,4294966972),("strict-stage-budget",len(payload),decode,q.BUDGET-1,4294966894),("zero-decoder-budget",len(payload),0,q.BUDGET,q.own.BUDGET)):
            init=b"\xa5"*size;abi,code,b=invoke(name,raw,init,db,budget);native+=1
            require((abi,code,b)==(0,want,init),(label,abi,code,want));observations.append({"id":label,"no_write":True,"actual_return":code})
            controls.append(q.record(name,raw,init,binding,db,budget,want,init))
    save("native-controls.json",controls);disposable=0
    for i in range(0,len(controls),4):
        segment=controls[i:i+4];r=run_native_batch(data,signatures(),segment,timeout_ms=60000,memory_bytes=512<<20,foreign_buffer_exports=q.MANIFEST)
        require(r["status"]=="returned" and r["termination_confirmed"] and r["report"]["complete"],"actual disposable linked module execution")
        for w,g in zip(segment,r["report"]["observations"],strict=True):require(not g.get("mismatch",False) and {k:g.get(k) for k in w["expected"]}==w["expected"],"actual disposable module outcome")
        save("native-"+str(i)+".json",r);disposable+=len(segment)
    report={"schema":"hepta.hia.experimental.ndu-direct-module-native-response.v1","authority":"DENY_ALL","status":"completed","module_emission":receipt,"link":link_observation,"selected_manifest_sha256":selected.manifest_sha256,"provider_binding_digest":sha(q.DOMAIN+binding),"actual_native_calls":native,"genuine_original_semantic_response_exact":good,"genuine_original_refused_exact":refused,"outside_bounded_only":outside,"actual_foreign_refused":abi_refused,"disposable_native":disposable,"actual_refusal_controls":negatives,"original_identity":original["original_identity"],"original_binary_sha256":original["binary_sha256"],"original_build_receipt_sha256":original["build_receipt_sha256"],"observations":observations,"wall_ns":time.monotonic_ns()-start,"scope":"actual independent hosted Direct typed module machine emission and actual four-object link; complete verified whole source and exact body/relocation equivalence, original native selfhost/cold/production still open"}
    save("report.json",report);print(json.dumps({k:v for k,v in report.items() if k not in ("module_emission","observations")},indent=2,sort_keys=True))
if __name__=="__main__":main()
