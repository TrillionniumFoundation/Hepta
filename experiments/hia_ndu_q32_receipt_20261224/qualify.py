"""Actual bounded recursive evidence frame and existing HIA-native SHA256.

No host computation substitutes for the selected native digest. The independent
host oracle and genuine original corrected Rust bridge are comparison arms.
"""
from pathlib import Path
import argparse, ctypes, hashlib, json, struct, subprocess, sys, time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(Path(__file__).parent.parent/"hia_ndu_q32_numeric_path_20261224"))
from qualify import original_request
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine,compile_program_machine
from hepta.hia_agent_runner import run_reference_batch,run_native_batch,_sealed_native_functions
from hepta.hia_agent_buffers import PROFILE,buffer_observation
Q=1<<32;L=1_000_000*Q;M=(1<<64)-1
DOMAIN=b"hepta.ndu.recursive-utility.scalar.q32.v1"
COEFF=b"hia.ndu.discounted-path.q32.v1"
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(data):return hashlib.sha256(data).hexdigest()
def word(x,order):return int(x&M).to_bytes(8,order)
def pack(values,order="little"):return b"".join(word(x,order) for x in values)
def source_build(source,name,params,out,extent=65536):
    raw=source.read_bytes();p=assemble_program(raw);manifest=((name,extent),)
    image=emit_program_machine(p,foreign_buffer_exports=manifest)
    require(name in image.exports and image.foreign_buffer_exports==manifest,"exact explicit ABI manifest")
    obj=out/(name+".o");obj.write_bytes(image.object_bytes)
    lib=out/(name+".so");compile_program_machine(image,program=p,output=lib,kind="shared",linker="ld")
    data=lib.read_bytes();sigs={name:{"params":params,"returns":["u32"],"abi":PROFILE,"max_buffer_bytes":extent}}
    return p,data,manifest,sigs,{"source_sha256":sha(raw),"core_sha256":p.sha256,
       "object_sha256":image.sha256,"linked_sha256":sha(data)}
def owned(fn,raw,initials):
    guard=b"\xd4"*32
    source=ctypes.create_string_buffer(guard+raw+guard,len(raw)+64)
    live=[ctypes.create_string_buffer(guard+v+guard,len(v)+64) for v in initials]
    args=[ctypes.addressof(source)+32,len(raw)]
    for b,v in zip(live,initials,strict=True):args.extend((ctypes.addressof(b)+32,len(v)))
    status=int(fn(*args))
    require(status>>32==0 and source.raw==guard+raw+guard,"ABI/immutable owner failure")
    require(all(b.raw[:32]==guard and b.raw[-32:]==guard for b in live),"native write outside owner bytes")
    return status&0xffffffff,[b.raw[32:-32] for b in live]
def cases():
    rows=[]
    def add(name,terminal,events,error=None,frame_status=0,mutation=None):
        req=original_request(name,terminal,events)
        if mutation:mutation(req)
        rows.append({"id":name,"request":req,"error":error,"frame_status":frame_status})
    add("zero",0,[(0,Q)])
    add("negative",0,[(-Q,Q)])
    for i,term in enumerate([Q//2,-Q//2,3*Q//2,-3*Q//2,0,L,-L,L-1,-L+1]):
        add(f"tie-{i}",term,[(0,1)])
    for n in (2,3,8,31,64,512):
        add("horizon-"+str(n),0,[((i%11-5)*Q,Q//2+(i%3)-1) for i in range(n)])
    add("duplicate-event",0,[(0,Q),(0,Q)],"DuplicateEvent",6,
        lambda r:r["candidates"][1]["events"][1].update(event_digest=r["candidates"][1]["events"][0]["event_digest"]))
    add("same-digest-prefix-distinct",0,[(0,Q),(0,Q),(0,Q)],mutation=lambda r:[e.update(event_digest="1"*16+str(i+1)*48) for i,e in enumerate(r["candidates"][1]["events"])])
    add("late-duplicate-event",0,[(0,Q)]*64,"DuplicateEvent",6,lambda r:r["candidates"][1]["events"][-1].update(event_digest=r["candidates"][1]["events"][0]["event_digest"],discount_q32=-1))
    add("zero-event",0,[(0,Q)],"zero",4,lambda r:r["candidates"][1]["events"][0].update(event_digest="0"*64))
    add("zero-preference",0,[(0,Q)],"zero",4,lambda r:r["candidates"][1]["events"][0].update(preference_digest="0"*64))
    add("zero-support",0,[(0,Q)],"zero",4,lambda r:r["candidates"][1].update(support_digest="0"*64))
    add("zero-objective",0,[(0,Q)],"zero",4,lambda r:r.update(objective_digest="0"*64))
    add("invalid-discount",0,[(0,-1)],"InvalidDiscount",7)
    add("invalid-instant",0,[(L+1,0)],"InvalidBounds",3)
    add("invalid-terminal",L+1,[(0,0)],"InvalidBounds",3)
    add("projection",L,[(L,Q)],"projected utility is unsupported",8)
    add("horizon-zero",0,[],"Horizon",1)
    add("horizon-over",0,[(0,0)]*513,"Horizon",1)
    return rows
def context_bytes(req,c,hash_native):
    units=json.dumps({"utility":req["utility_unit"],"resource":req["resource_unit"],"risk":req["risk_unit"],
      "fixed_point":"signed-Q32-nearest-ties-even"},sort_keys=True,separators=(",",":")).encode()
    return b"".join((bytes.fromhex(req["objective_digest"]),hash_native(bytes.fromhex(req["snapshot_digest"])+c["id"].encode()),
                     hash_native(COEFF),hash_native(units),bytes.fromhex(c["support_digest"])))
def path_input(c):
    return pack([len(c["events"]),c["terminal_q32"]]+[x for e in c["events"] for x in (e["instant_q32"],e["discount_q32"])])
def receipt_input(ctx,c,values,order):
    b=ctx+pack([c["terminal_q32"],-L,L,len(c["events"])],order)
    for i,e in enumerate(c["events"],1):
        b+=word(i,order)+bytes.fromhex(e["event_digest"])+bytes.fromhex(e["preference_digest"])+pack([e["instant_q32"],e["discount_q32"]],order)
    return b+pack(values,order)+b"\0"*4
def observed_case(name,raw,initial,status,expected):
    return {"function":name,"arguments":[{"bytes_hex":raw.hex()},{"bytes_hex":initial.hex()}],
      "expected":{"status":"returned","values":[status],"buffers":[buffer_observation(0,"readbuf",raw),buffer_observation(1,"mutbuf",expected)]}}
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("oracle-hepta-root","identity","output"):ap.add_argument("--"+name,type=Path,required=True)
    a=ap.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    def save(name,data):(out/name).write_text(json.dumps(data,indent=2,sort_keys=True)+"\n")
    start=time.monotonic_ns();requests=cases();save("original-requests.json",requests)
    oracle_script=Path(__file__).parent.parent/"hia_ndu_q32_rank_20261224/original_oracle.py"
    subprocess.run([sys.executable,"-B",str(oracle_script),"--oracle-hepta-root",str(a.oracle_hepta_root.resolve()),
      "--identity",str(a.identity.resolve()),"--cases",str(out/"original-requests.json"),"--output",str(out/"original-responses.json")],check=True,timeout=120)
    oracle=json.loads((out/"original-responses.json").read_bytes())
    path_source=Path(__file__).parent.parent/"hia_ndu_q32_numeric_path_20261224/q32_path.hepta"
    path,path_data,_,path_sigs,path_identity=source_build(path_source,"q32_numeric_path",["readbuf","mutbuf"],out,16384)
    frame,frame_data,fm,fs,fi=source_build(Path(__file__).with_name("q32_receipt_frame.hepta"),"q32_receipt_frame",["readbuf","mutbuf"],out)
    source_helpers={f["name"]:f for f in path.as_dict()["functions"] if f["name"] in ("q32_step","in_bounds")}
    require({f["name"]:f for f in frame.as_dict()["functions"] if f["name"] in source_helpers}==source_helpers,"exact previous numeric semantics drift")
    _hash,hash_data,hm,hs,hi=source_build(ROOT/"examples/hia_bootstrap/sha256.hepta","f0",["readbuf","mutbuf","mutbuf"],out)
    observations=[];controls=[];hash_calls=0;path_calls=0;accepted=0;rejected=0;full_frames=0;one_valid=None;max_observed=None;hash_observed=0
    with _sealed_native_functions(path_data,path_sigs) as native_path,_sealed_native_functions(frame_data,fs) as native_frame,_sealed_native_functions(hash_data,hs) as native_hash:
        def native_sha(raw):
            nonlocal hash_calls
            status,b=owned(native_hash["f0"],raw,[b"\xa5"*32,b"\x5a"*1088]);hash_calls+=1
            require(status==32 and b[0]==hashlib.sha256(raw).digest(),("HIA SHA exact oracle",status,len(raw),b[0].hex()))
            return b[0]
        for item,result in zip(requests,oracle["rows"],strict=True):
            require(item["id"]==result["id"],"original ordering")
            if item["error"]:
                require(result["status"]=="refused" and item["error"].lower() in result["error"].lower(),(item["id"],result))
                rejected+=1
                # invalid objective affects all; otherwise target candidate path.
                cand=[item["request"]["candidates"][1]]
            else:
                require(result["status"]=="returned",(item["id"],result))
                accepted+=1;cand=item["request"]["candidates"]
            for c in cand:
                ctx=context_bytes(item["request"],c,native_sha)
                n=len(c["events"])
                pstatus,pout=owned(native_path["q32_numeric_path"],path_input(c),[b"\xa5"*8*(n+1)]);path_calls+=1
                values=list(struct.unpack("<"+"q"*(n+1),pout[0])) if pstatus==0 else [0]*n+[c["terminal_q32"]]
                raw=receipt_input(ctx,c,values,"little")
                initial=b"\xa5"*(len(DOMAIN)+len(raw))
                status,b=owned(native_frame["q32_receipt_frame"],raw,[initial]);actual=b[0]
                exp_status=item["frame_status"]
                require(status==exp_status,(item["id"],status,exp_status))
                if status:
                    require(actual==initial,"refusal wrote frame")
                    expected=initial;digest=None
                else:
                    require(pstatus==0,"unadmitted numeric path entered frame")
                    expected=DOMAIN+receipt_input(ctx,c,values,"big")
                    require(actual==expected,"actual native canonical frame differs")
                    digest=native_sha(actual).hex();hash_observed+=1;full_frames+=1
                    real=next(x for x in result["response"]["paths"] if x["id"]==c["id"])
                    require(values==real["values_q32"] and digest==real["recursive_evidence_digest"],("original digest differs",item["id"],c["id"],digest,real["recursive_evidence_digest"]))
                    if item["id"]=="horizon-512" and c["id"]=="candidate":
                        max_observed={"horizon":n,"native_frame_hex":actual.hex(),"native_frame_sha256":sha(actual),"native_digest":digest,
                                      "rust_digest":real["recursive_evidence_digest"],"actual_native_values":values}
                    if item["id"]=="horizon-3" and c["id"]=="candidate":one_valid=raw
                controls.append((item["id"],c["id"],n,observed_case("q32_receipt_frame",raw,initial,status,expected)))
                observations.append({"id":item["id"],"candidate":c["id"],"horizon":n,"status":status,"native_frame_bytes":len(actual),
                   "native_frame_sha256":sha(actual),"native_digest":digest,"numeric_status":pstatus})
        require(one_valid is not None,"missing actual valid mutation seed")
        def edit(raw,offset,data):return raw[:offset]+data+raw[offset+len(data):]
        n=3;base=192+88*n
        for name,raw,length,status in (("short-input",one_valid[:191],len(one_valid)+41,2),
         ("extra-input",one_valid+b"\0",len(one_valid)+41,2),("short-output",one_valid,len(one_valid)+40,2),
         ("bad-lower",edit(one_valid,168,word(-L+1,"little")),len(one_valid)+41,3),
         ("wrong-seq",edit(one_valid,192,word(2,"little")),len(one_valid)+41,5),
         ("late-seq",edit(one_valid,192+88*2,word(2,"little")),len(one_valid)+41,5),
         ("duplicate-full-digest",edit(one_valid,192+88*2+8,one_valid[200:232]),len(one_valid)+41,6),
         ("late-zero-context",edit(one_valid,128,b"\0"*32),len(one_valid)+41,4),
         ("late-zero-preference",edit(one_valid,192+88*2+40,b"\0"*32),len(one_valid)+41,4),
         ("bad-terminal-value",edit(one_valid,base+8*n,word(1,"little")),len(one_valid)+41,9),
         ("wrong-late-vector",edit(one_valid,base+8,word(593,"little")),len(one_valid)+41,9),
         ("nonzero-projection-count",edit(one_valid,len(one_valid)-1,b"\x01"),len(one_valid)+41,8)):
            init=b"\xa5"*length
            require(owned(native_frame["q32_receipt_frame"],raw,[init])==(status,[init]),("atomic refusal",name))
            controls.append((name,"byte-control",n,observed_case("q32_receipt_frame",raw,init,status,init)))
            observations.append({"id":name,"candidate":"byte-control","horizon":n,"status":status,"native_frame_bytes":length,"native_frame_sha256":sha(init)})
    save("native-observations.json",observations);require(max_observed is not None,"missing actual maximum receipt")
    save("maximum-observed.json",max_observed)
    all_cases=[x[-1] for x in controls];save("frame-native-cases.json",all_cases)
    # Separate unchanged 60s reference gate for the quadratic max-horizon path.
    vm_cases=[x[-1] for x in controls if x[2]<=64]
    vm_max_cases=[x[-1] for x in controls if x[2]>64]
    vm=run_reference_batch(frame,vm_cases,timeout_ms=60000,memory_bytes=512*1024*1024,foreign_buffer_exports=fm)
    vm_max=run_reference_batch(frame,vm_max_cases,timeout_ms=60000,memory_bytes=512*1024*1024,foreign_buffer_exports=fm)
    nr=run_native_batch(frame_data,fs,all_cases,timeout_ms=60000,memory_bytes=512*1024*1024,foreign_buffer_exports=fm)
    for arm,obs,items in (("vm",vm,vm_cases),("vm-max",vm_max,vm_max_cases),("native",nr,all_cases)):
        require(obs["status"]=="returned" and obs["termination_confirmed"] and obs["report"]["complete"],(arm,obs["status"]))
        for c,o in zip(items,obs["report"]["observations"],strict=True):
            require(not o.get("mismatch",False) and {k:o[k] for k in c["expected"]}==c["expected"],(arm,o,c))
        save(arm+"-frame-observations.json",obs)
    report={"schema":"hepta.hia.experimental.ndu-q32-recursive-receipt.v1","status":"completed","authority":"DENY_ALL",
       "frame":fi,"numeric_path":path_identity,"existing_sha":hi,"exact_previous_numeric_helpers_retained":True,
       "genuine_original_accepted_requests":accepted,"genuine_original_refusals":rejected,"native_numeric_calls":path_calls,
       "actual_native_sha_calls":hash_calls,"complete_original_receipt_digests_equal":hash_observed,"complete_native_frame_bytes_equal":full_frames,
       "actual_guarded_frame_calls":len(controls),"actual_no_write_frame_refusals":sum(bool(x["status"]) for x in observations),
       "independent_vm_frame_passed":len(vm_cases)+len(vm_max_cases),"independent_vm_max_passed":len(vm_max_cases),"disposable_native_frame_passed":len(all_cases),"maximum_native_horizon":512,
       "maximum_raw_frame_bytes":len(bytes.fromhex(max_observed["native_frame_hex"])),"maximum_native_digest":max_observed["native_digest"],
       "original_identity":oracle["original_identity"],"original_binary_sha256":oracle["binary_sha256"],"original_build_receipt_sha256":oracle["build_receipt_sha256"],
       "scope":"exact original recursive path receipt frame/digest for fixed bridge profile; identity provenance/request digest/controller not supplied by this component",
       "wall_ns":time.monotonic_ns()-start}
    save("report.json",report);print(json.dumps(report,indent=2,sort_keys=True))
if __name__=="__main__":main()
