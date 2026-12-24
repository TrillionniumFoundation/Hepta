"""Actual private HIA owner with exact original raw-wire projection."""
from pathlib import Path
import argparse,ctypes,hashlib,importlib.util,json,struct,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
prev=load("previous_wire",HERE.parent/"hia_ndu_q32_wire_binding_20261224/qualify.py");ev=prev.ev;receipt=prev.receipt;rank=prev.rank
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine,compile_program_machine
from hepta.hia_agent_runner import _sealed_native_functions,run_reference_batch,run_native_batch
from hepta.hia_agent_buffers import PROFILE,buffer_observation
from hepta.hia_json_decode_native import arena_sizes
P128="owned_wire_128k";P1M="owned_wire_1m";CAPS={P128:(131072,8192,16,720960),P1M:(1048576,524289,128,38797432)}
SCOPE=4294966982;BUDGET=4294966983;ALLOC=4294966984;PROFILE_ERROR=4294966981
TYPES=["readbuf","mutbuf","u64","u64","u64"];MANIFEST=tuple((n,1<<20) for n in sorted(CAPS))
def require(x,msg):
    if not x:raise RuntimeError(msg)
def sha(x):return hashlib.sha256(x).hexdigest()
def cases():
    rows=prev.cases()
    # Retain every exact bounded prior raw request, including explicit outside-lane.
    for row in rows:
        row["profile"]=P128
    sample=next(c for c in rows if c["id"]=="raw-whitespace")
    base=bytes.fromhex(sample["wire_hex"])
    outside=next(c for c in rows if c["id"]=="larger-original-valid-wire")
    rows.append({**outside,"id":"full-owner-accepted-131073","expected":"accepted","profile":P1M})
    rows.append({"id":"full-owner-exact-1m","wire_hex":(b" "*(1048576-len(base))+base).hex(),"expected":"accepted","profile":P1M})
    rows.append({"id":"full-owner-over-1m","wire_hex":(b" "*(1048577-len(base))+base).hex(),"expected":"over-foreign-cap","profile":P1M})
    # A physically large typed request, not merely whitespace padding.
    src=json.loads(base);src["generation"]=29;src["snapshot_digest"]=sha(b"original-owned-large")
    src["candidates"]=[rank.candidate("large-owned","abstain")]
    for i in range(8):
        src["candidates"].append(rank.candidate("large-owned",f"candidate{i}",verified=True,
            events=[(((j+i)%13-6)*(1<<32),(1<<31)+(j%3)-1) for j in range(512)]))
    data=prev.canonical(src);require(800000<len(data)<=1048576,"large typed original fixture")
    rows.append({"id":"full-owner-eight-horizon512","wire_hex":data.hex(),"expected":"accepted","profile":P1M})
    # Also verify same original refusal under the full profile.
    for name in ("negative-zero-signed","candidate-cost-before-digest","event-duplicate-before-discount","projection-before-later-candidate","missing-abstain"):
        row=next(c for c in rows if c["id"]==name);rows.append({**row,"id":"full-owner-"+name,"profile":P1M})
    return rows
def signatures():
    return {n:{"params":TYPES,"returns":["u32"],"abi":PROFILE,"max_buffer_bytes":1<<20} for n in CAPS}
def borrowed(fn,wire,initial,role,ordinal,budget):
    guard=b"\xaa"*32;inp=ctypes.create_string_buffer(guard+wire+guard,len(wire)+64)
    dst=ctypes.create_string_buffer(guard+initial+guard,len(initial)+64)
    result=int(fn(ctypes.addressof(inp)+32,len(wire),ctypes.addressof(dst)+32,len(initial),role,ordinal,budget))
    require(inp.raw==guard+wire+guard and dst.raw[:32]==guard and dst.raw[-32:]==guard,"native owned input/canary failure")
    return result>>32,result&0xffffffff,dst.raw[32:-32]
def case_record(profile,wire,initial,role,ordinal,budget,status,output,abi=0):
    obs={"status":"abi_rejected","abi_status":abi} if abi else {"status":"returned","values":[status]}
    obs["buffers"]=[buffer_observation(0,"readbuf",wire),buffer_observation(1,"mutbuf",output)]
    return {"function":profile,"arguments":[{"bytes_hex":wire.hex()},{"bytes_hex":initial.hex()},role,ordinal,budget],"expected":obs}
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ("oracle-hepta-root","identity","output"):ap.add_argument("--"+n,required=True,type=Path)
    a=ap.parse_args();out=a.output.resolve();out.mkdir(exist_ok=False,parents=True)
    def save(n,x):(out/n).write_text(json.dumps(x,indent=2,sort_keys=True)+"\n")
    began=time.monotonic_ns();rows=cases();save("original-owned-raw-requests.json",rows)
    subprocess.run([sys.executable,"-B",str(HERE.parent/"hia_ndu_q32_wire_binding_20261224/original_raw_oracle.py"),
       "--oracle-hepta-root",str(a.oracle_hepta_root.resolve()),"--identity",str(a.identity.resolve()),
       "--cases",str(out/"original-owned-raw-requests.json"),"--output",str(out/"original-owned-raw-responses.json")],check=True,timeout=120)
    original=json.loads((out/"original-owned-raw-responses.json").read_bytes())
    raw=(HERE/"q32_owned_wire.hepta").read_bytes();p=assemble_program(raw);img=emit_program_machine(p,foreign_buffer_exports=MANIFEST)
    obj=out/"owned.o";obj.write_bytes(img.object_bytes);lib=out/"owned.so"
    compile_program_machine(img,program=p,output=lib,kind="shared",linker="ld");data=lib.read_bytes()
    sigs=signatures()
    _,pd,pm,ps,pi=ev.build(HERE.parent/"hia_ndu_q32_numeric_path_20261224/q32_path.hepta",{"q32_numeric_path":["readbuf","mutbuf"]},"path",out,16384)
    _,hd,hm,hs,hi=ev.build(ROOT/"examples/hia_bootstrap/sha256.hepta",{"f0":["readbuf","mutbuf","mutbuf"]},"sha",out,1<<20)
    controls=[];observations=[];accepted=0;refused=0;outside=0;over=0;native_calls=0;path_calls=0;hash_calls=0;refusal_no_write=0
    # Raw owner outputs are the only selected typed values. Original raw wire
    # is held unchanged and hashed by the actual existing native SHA owner.
    with _sealed_native_functions(data,sigs) as native,_sealed_native_functions(pd,ps) as path,_sealed_native_functions(hd,hs) as hashf:
        def call(profile,wire,role,ordinal,initial,keep=False):
            nonlocal native_calls,refusal_no_write
            budget=CAPS[profile][3];abi,status,output=borrowed(native[profile],wire,initial,role,ordinal,budget);native_calls+=1
            if abi or status>=4294966981:
                require(output==initial,"native owned scope/error output changed");refusal_no_write+=bool(initial)
            if keep or abi or status>=4294966981:controls.append(case_record(profile,wire,initial,role,ordinal,budget,status,output,abi))
            return abi,status,output
        for c,r in zip(rows,original["rows"],strict=True):
            wire=bytes.fromhex(c["wire_hex"]);profile=c["profile"];stage=c["expected"]
            require(c["id"]==r["id"],"raw original order")
            if stage=="over-foreign-cap":
                require(r["status"]=="refused",(c["id"],r))
                abi,status,output=call(profile,wire,1,0,b"\xa5"*240,False)
                require(abi==1 and output==b"\xa5"*240,"actual foreign extent refusal");over+=1
                # The existing disposable runner's public case shape refuses
                # oversized arguments before dispatch; preserve actual direct
                # raw wrapper control separately, not as an admitted run case.
                controls.pop();observations.append({"id":c["id"],"original_error":r["error"],"native_abi_refusal":abi});continue
            if stage=="outside-profile":
                require(r["status"]=="returned","actual original accepted outside bounded lane")
                abi,code,output=call(profile,wire,1,0,b"\xa5"*240,True)
                require(abi==0 and code==SCOPE,"bounded lane cap guard");outside+=1
                observations.append({"id":c["id"],"original":"accepted","native_status":code,"scope":"outside-bounded-only"});continue
            if stage=="accepted":require(r["status"]=="returned",(c["id"],r))
            else:require(r["status"]=="refused" and c["error"].lower() in r["error"].lower(),(c["id"],r,c["error"]))
            keep=len(wire)<6000 or c["id"] in ("full-owner-exact-1m","full-owner-accepted-131073")
            abi,code,_=call(profile,wire,0,0,b"",keep);require(abi==0,"shape ABI")
            where=None
            if code>=0xfffffffc:where="decoder"
            elif code:where="shape"
            else:
                abi,code,h=call(profile,wire,1,0,b"\xa5"*240,keep);require(abi==0,"header ABI")
                if code>=4294966981:where="header"
                else:
                    require(code==240,"actual private header extent")
                    req,n=prev.header_materialize(h);native_paths={}
                    for ordinal in range(n):
                        abi,code,o=call(profile,wire,2,ordinal,b"\xa5"*41208,keep and ordinal==0);require(abi==0,"candidate ABI")
                        if code>=4294966981:where="candidate";break
                        require(248<=code<=41208 and o[code:]==b"\xa5"*(41208-code),"owned candidate exact output extent")
                        candidate=prev.candidate_materialize(o[:code]);req["candidates"].append(candidate)
                        pathraw=receipt.path_input(candidate)
                        code,vals=prev.own(path["q32_numeric_path"],ps["q32_numeric_path"]["params"],[pathraw,b"\xa5"*8*(len(candidate["events"])+1)]);path_calls+=1
                        if code:where="numeric";break
                        native_paths[candidate["id"]]=list(struct.unpack("<"+"q"*(len(candidate["events"])+1),vals[0]))
                    if where is None:
                        abi,code,_=call(profile,wire,3,0,b"",keep);require(abi==0,"finish ABI")
                        if code:where="finish"
            if stage!="accepted":
                require(where==stage and(c.get("code") is None or code==c["code"]),(c["id"],where,code,stage,c.get("code")))
                refused+=1;observations.append({"id":c["id"],"profile":profile,"native_stage":where,"native_status":code,"original_error":r["error"]});continue
            require(where is None and code==0,(c["id"],where,code))
            # Independent original and host oracles, not the selected values.
            require(req==json.loads(wire),"native private projected request differs")
            for original_path in r["response"]["paths"]:
                require(native_paths[original_path["id"]]==original_path["values_q32"],"native same-owner path differs from genuine original")
            code,dig=prev.own(hashf["f0"],hs["f0"]["params"],[wire,b"\xa5"*32,b"\x5a"*1088]);hash_calls+=1
            require(code==32 and dig[0].hex()==r["response"]["request_digest"]==sha(wire),"actual native exact original raw wire digest")
            accepted+=1
            arena,work=arena_sizes(len(wire),CAPS[profile][1],CAPS[profile][2])
            observations.append({"id":c["id"],"profile":profile,"wire_bytes":len(wire),"private_arena_allocation":arena,"private_work_allocation":work,
               "native_raw_request_sha256":dig[0].hex(),"original_raw_request_sha256":r["response"]["request_digest"],
               "exact_native_projected_typed_fields_equal":True,"complete_native_numeric_paths_equal":len(native_paths)})
    # Actual normal machine image is independently loaded and called through
    # snapshot runner. Large cases are partitioned under existing 8MiB wire cap.
    save("owned-controls.json",controls);save("native-owned-observations.json",observations)
    def batches(items):
        group=[];size=0
        for c in items:
            weight=sum(len(x["bytes_hex"]) for x in c["arguments"] if type(x) is dict)
            if group and(len(group)>=8 or size+weight>4*1024*1024):
                yield group;group=[];size=0
            group.append(c);size+=weight
        if group:yield group
    def compare(arm,items,fn):
        n=0
        for i,group in enumerate(batches(items)):
            r=fn(group);require(r["status"]=="returned" and r["termination_confirmed"] and r["report"]["complete"],(arm,i,r["status"]))
            for c,v in zip(group,r["report"]["observations"],strict=True):
                require(not v.get("mismatch",False) and {k:v[k] for k in c["expected"]}==c["expected"],(arm,i,c["function"],v["status"]))
            save(arm+"-"+str(i)+".json",r);n+=len(group)
        return n
    npass=compare("disposable-native",controls,lambda x:run_native_batch(data,sigs,x,timeout_ms=60000,memory_bytes=512*1024*1024,foreign_buffer_exports=MANIFEST))
    # The ordinary VM gate is deliberately a bounded representative subset:
    # all small local refusal cases and one successful role per profile. Full
    # raw 1MiB has private heap above the ordinary VM budget and is Direct.
    vm=[];seen=set()
    for c in controls:
        if len(c["arguments"][0]["bytes_hex"])>=12000 or c["expected"]["status"]!="returned":continue
        key=(c["function"],c["arguments"][2])
        if c["expected"]["values"][0]>=4294966981 or key not in seen:
            vm.append(c)
        if c["expected"]["values"][0]<4294966981:seen.add(key)
    vpass=compare("vm",vm,lambda x:run_reference_batch(p,x,timeout_ms=60000,memory_bytes=512*1024*1024,foreign_buffer_exports=MANIFEST))
    report={"schema":"hepta.hia.experimental.ndu-q32-owned-wire.v1","status":"completed","authority":"DENY_ALL",
       "source_sha256":sha(raw),"core_sha256":p.sha256,"object_sha256":img.sha256,"linked_sha256":sha(data),
       "native_actual_owner_calls":native_calls,"native_path_calls":path_calls,"native_raw_sha_calls":hash_calls,
       "original_raw_accepted_projected":accepted,"original_raw_refused":refused,"original_accepted_outside_128k_scope":outside,
       "actual_original_and_foreign_over_1m_refusals":over,"native_no_write_refusals":refusal_no_write,
       "disposable_native_cases":npass,"independent_vm_cases":vpass,"allocator_failures_separate_qualification":"qualify_allocator.py",
       "max_profile_bytes":{n:list(c) for n,c in CAPS.items()},"original_identity":original["original_identity"],
       "original_binary_sha256":original["binary_sha256"],"original_build_receipt_sha256":original["build_receipt_sha256"],
       "scope":"same native HIA owner decoder + typed original request projection, raw exact hash and complete numerical paths; separate bounded/full raw profiles, not response/adoption or full selfhost",
       "wall_ns":time.monotonic_ns()-began}
    save("report.json",report);print(json.dumps(report,indent=2,sort_keys=True))
if __name__=="__main__":main()
