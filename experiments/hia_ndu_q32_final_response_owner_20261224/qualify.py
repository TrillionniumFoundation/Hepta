"""Actual one-call native complete NDU advisory response versus genuine original raw output."""
from pathlib import Path
import argparse,ctypes,hashlib,importlib.util,json,subprocess,sys,time
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
sp=importlib.util.spec_from_file_location("previous_eval_owner",HERE.parent/"hia_ndu_q32_native_evaluation_owner_20261224/qualify.py");q=importlib.util.module_from_spec(sp);sp.loader.exec_module(q)
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine,compile_program_machine
from hepta.hia_agent_runner import _sealed_native_functions,run_native_batch,run_reference_batch
from hepta.hia_agent_buffers import buffer_observation
from hepta.hia_json_decode_native import arena_sizes
from hepta.hia_json_preflight_native import scratch_sizes
from selection import SelectedArtifact,manifest,sha,DOMAIN,MANIFEST,NAMES,TYPES,signatures,canonical,invoke_raw
own=q.q.q.own
PROFILE_NAMES={own.P128:NAMES[0],own.P1M:NAMES[1]}
BUDGET=600000;OUT=440960
def require(x,msg):q.require(x,msg)
def expected(r,binding):
    identity={"authority":"DENY_ALL","profile":"hia-direct-q32-owned-advisory-v1","provider_binding_digest":sha(DOMAIN+binding),"safety_certificate":False,"schema":"hepta.hia.experimental.ndu-native-identity.v1"}
    return json.dumps({**r,"schema":"hepta.hia.experimental.ndu-response.v1","identity":identity},sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def record(name,wire,initial,binding,decode,budget,code,out):
    return {"function":name,"arguments":[{"bytes_hex":wire.hex()},{"bytes_hex":initial.hex()},{"bytes_hex":binding.hex()},decode,budget],"expected":{"status":"returned","values":[code],"buffers":[buffer_observation(0,"readbuf",wire),buffer_observation(1,"mutbuf",out),buffer_observation(2,"readbuf",binding)]}}
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("oracle-hepta-root","identity","cases","output"):ap.add_argument("--"+name,type=Path,required=True)
    a=ap.parse_args();out=a.output.resolve();out.mkdir(exist_ok=False,parents=True)
    def save(n,x):(out/n).write_text(json.dumps(x,indent=2,sort_keys=True)+"\n")
    start=time.monotonic_ns();rows=json.loads(a.cases.read_bytes());save("original-raw-cases.json",rows)
    subprocess.run([sys.executable,"-B",str(HERE.parent/"hia_ndu_q32_wire_binding_20261224/original_raw_oracle.py"),"--oracle-hepta-root",str(a.oracle_hepta_root.resolve()),"--identity",str(a.identity.resolve()),"--cases",str(out/"original-raw-cases.json"),"--output",str(out/"original-raw-responses.json")],check=True,timeout=120)
    original=json.loads((out/"original-raw-responses.json").read_bytes())
    source=(HERE/"q32_final_response_owner.hepta").read_bytes();p=assemble_program(source);img=emit_program_machine(p,foreign_buffer_exports=MANIFEST)
    lib=out/"final-response-owner.so";(out/"final-response-owner.o").write_bytes(img.object_bytes);compile_program_machine(img,program=p,output=lib,kind="shared",linker="ld");data=lib.read_bytes()
    manifest_raw=manifest(source,p,img,data);(out/"selected-artifact.json").write_bytes(manifest_raw)
    selected=SelectedArtifact(manifest_raw,sha(manifest_raw),source,img.object_bytes,data)
    # Selection controls occur before any native call; even an altered manifest with its
    # own correct hash cannot change the actual supplied code, source or supported profile.
    failures=[]
    def refuse(label,m,w,s=source,o=img.object_bytes,l=data):
        try:SelectedArtifact(m,w,s,o,l)
        except (ValueError,RuntimeError):failures.append(label)
        else:raise RuntimeError("selection accepted mutation "+label)
    refuse("wrong-manifest-digest",manifest_raw,"0"*64)
    refuse("wrong-source",manifest_raw,sha(manifest_raw),source+b"\n")
    refuse("wrong-object",manifest_raw,sha(manifest_raw),o=img.object_bytes[:-1]+bytes([img.object_bytes[-1]^1]))
    refuse("wrong-linked",manifest_raw,sha(manifest_raw),l=data[:-1]+bytes([data[-1]^1]))
    bad=canonical({**json.loads(manifest_raw),"profile":"forged"});refuse("profile-identity",bad,sha(bad))
    bad=manifest_raw[:-1]+b',"authority":"DENY_ALL"}';refuse("duplicate-manifest-key",bad,sha(bad))
    ev=own.ev
    _,cd,cm,cs,ci=ev.build(ROOT/"examples/hia_bootstrap/json_canonical.hepta",{"f0":["readbuf","mutbuf","mutbuf"]},"canonical",out,1<<20)
    native=good=refused=outside=abi_refused=canon_calls=0;observations=[];controls=[];sample=None
    binding=selected.binding
    with selected.native() as invoke,_sealed_native_functions(cd,cs) as canonicalf,_sealed_native_functions(data,signatures()) as raw_diagnostic:
        for c,z in zip(rows,original["rows"],strict=True):
            require(c["id"]==z["id"],"exact original raw case ordering")
            wire=bytes.fromhex(c["wire_hex"]);profile=c["profile"];decode=own.CAPS[profile][3];name=PROFILE_NAMES[profile];stage=c["expected"];init=b"\xa5"*OUT
            if stage=="over-foreign-cap":
                abi,code,b=invoke(name,wire,init,decode,BUDGET);native+=1
                require(z["status"]=="refused" and abi==1 and b==init,"actual foreign refusal")
                abi_refused+=1;observations.append({"id":c["id"],"original_error":z["error"],"native_abi":abi});continue
            if stage=="outside-profile":
                require(z["status"]=="returned","outside bounded only");want=own.SCOPE;exp=init;outside+=1
            elif z["status"]=="returned":
                require(stage=="accepted","unexpected original acceptance")
                r=z["response"];payload=expected(r,binding);want=len(payload);exp=payload+init[want:];good+=1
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
                    require(want is not None,"missing native refusal class")
                exp=init;refused+=1
            abi,code,b=invoke(name,wire,init,decode,BUDGET);native+=1
            require(abi==0 and code==want and b==exp,(c["id"],abi,code,want,sha(b),sha(exp)))
            ob={"id":c["id"],"profile":profile,"wire_bytes":len(wire),"actual_return":code,"original_status":z["status"],"exact_output":True}
            if z["status"]=="returned" and stage=="accepted":
                r=z["response"];response=b[:want]
                require(b'"rustc"' not in response and json.loads(response)==json.loads(payload),"exact semantic native JSON")
                arena,work=arena_sizes(want,8192,16);key,_=scratch_sizes(want,8192,16)
                require(max(arena,work,key)<=1<<20,"native canonical profile")
                import struct
                ws=bytearray(arena);struct.pack_into("<QQ",ws,48,8192,16)
                rc,cb=own.prev.own(canonicalf["f0"],cs["f0"]["params"],[response,bytes(max(want,key)),bytes(ws)]);canon_calls+=1
                require(rc==want and cb[0][:rc]==response,"independent actual HIA JSON canonicalization")
                ob.update(output_bytes=want,output_sha256=sha(response),all_original_semantic_fields_exact=True,distinct_selected_provider=json.loads(response)["identity"],actual_original_evaluation_v2=r["evaluation_digest"],disposition=r["disposition"],advisory_candidate_id=r["advisory_candidate_id"],pareto_candidate_ids=r["pareto_candidate_ids"],rejected=r["rejected"])
                if c["id"]=="positive-tie":sample=(name,wire,decode,response)
                if c["id"].startswith("measured_usage_bounded_model_"):(out/(c["id"]+"-native.json")).write_bytes(response)
            else:ob.update(no_write=True,original_error=z.get("error"),stage=stage)
            observations.append(ob)
            if c["id"] in ("only-abstain","positive-tie","projection-before-later-candidate","missing-abstain","event-digest-mutated","preference-digest-mutated","evaluation-generation-u64-max") or c["id"].startswith("measured_usage_"):
                small=b"\xa5"*(want if want<=OUT else 240)
                controls.append(record(name,wire,small,binding,decode,BUDGET,want,exp[:len(small)]))
        require(sample is not None,"actual tie sample")
        name,wire,decode,payload=sample
        for label,size,budget,db,identity,want in (("short-output",len(payload)-1,BUDGET,decode,binding,4294966972),("zero-output",0,BUDGET,decode,binding,4294966972),("owner-budget-less",len(payload),BUDGET-1,decode,binding,4294966894),("owner-budget-more",len(payload),BUDGET+1,decode,binding,4294966894),("decoder-budget-zero",len(payload),BUDGET,0,binding,own.BUDGET),("short-binding",len(payload),BUDGET,decode,binding[:-1],4294966893),("zero-binding",len(payload),BUDGET,decode,bytes(96),4294966893),("zero-one-digest",len(payload),BUDGET,decode,binding[:32]+bytes(32)+binding[64:],4294966893)):
            initial=b"\xa5"*size;abi,code,b=(invoke(name,wire,initial,db,budget) if identity==binding else invoke_raw(raw_diagnostic[name],wire,initial,identity,db,budget));native+=1
            require((abi,code,b)==(0,want,initial),(label,abi,code,want));observations.append({"id":label,"actual_return":code,"no_write":True})
            controls.append(record(name,wire,initial,identity,db,budget,want,initial))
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
    nd,nrows=batch("native",controls,lambda x:run_native_batch(data,signatures(),x,timeout_ms=60000,memory_bytes=512<<20,foreign_buffer_exports=MANIFEST))
    vmcontrols=[controls[i] for i in (0,4,len(controls)-1)]
    vm,vrows=batch("vm",vmcontrols,lambda x:run_reference_batch(p,x,timeout_ms=60000,memory_bytes=512<<20,foreign_buffer_exports=MANIFEST))
    report={"schema":"hepta.hia.experimental.ndu-native-final-response-owner.v1","authority":"DENY_ALL","status":"completed","source_sha256":sha(source),"core_sha256":p.sha256,"object_sha256":img.sha256,"linked_sha256":sha(data),"provider_selected_manifest_sha256":selected.manifest_sha256,"provider_binding_digest":sha(DOMAIN+selected.binding),"provider_manifest_refusal_controls":failures,"native_calls":native,"genuine_original_semantic_response_exact":good,"genuine_original_refused_exact":refused,"outside_bounded_only":outside,"actual_foreign_refused":abi_refused,"actual_native_canonicalizer":ci,"actual_native_canonicalizer_calls":canon_calls,"disposable_native":nd,"vm_exact":vm,"vm_controls":vrows,"original_identity":original["original_identity"],"original_binary_sha256":original["binary_sha256"],"original_build_receipt_sha256":original["build_receipt_sha256"],"observations":observations,"wall_ns":time.monotonic_ns()-start,"scope":"entire bounded original raw to advisory JSON in one Direct native HIA owner; external exact artifact provider selection only, no host semantic materialization; no cold native module/selfhost or runtime/adoption authority"}
    save("report.json",report);print(json.dumps(report,indent=2,sort_keys=True))
if __name__=="__main__":main()
