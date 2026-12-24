"""Exact original corrected Rust raw wire versus one actual HIA owned rank call."""
from pathlib import Path
import argparse,ctypes,hashlib,importlib.util,json,struct,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location("owner_test",HERE.parent/"hia_ndu_q32_owned_wire_20261224/qualify.py");own=importlib.util.module_from_spec(spec);spec.loader.exec_module(own)
prev=own.prev;rank=own.rank
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine,compile_program_machine
from hepta.hia_agent_runner import _sealed_native_functions,run_native_batch,run_reference_batch
from hepta.hia_agent_buffers import PROFILE,buffer_observation
NAMES={own.P128:"rank_owner_128k",own.P1M:"rank_owner_1m"}
MANIFEST=tuple((n,1<<20) for n in sorted(NAMES.values()))
TYPES=["readbuf","mutbuf","u64","u64"];STAGE=163640;OUT=108856
def require(x,msg):
    if not x:raise RuntimeError(msg)
def signatures():return {n:{"params":TYPES,"returns":["u32"],"abi":PROFILE,"max_buffer_bytes":1<<20} for n in NAMES.values()}
def call(fn,wire,init,decode,stage=STAGE):
    guard=b"\xac"*32
    src=ctypes.create_string_buffer(guard+wire+guard,len(wire)+64)
    dst=ctypes.create_string_buffer(guard+init+guard,len(init)+64)
    z=int(fn(ctypes.addressof(src)+32,len(wire),ctypes.addressof(dst)+32,len(init),decode,stage))
    require(src.raw==guard+wire+guard and dst.raw[:32]==guard and dst.raw[-32:]==guard,"actual native input/canary")
    return z>>32,z&0xffffffff,dst.raw[32:-32]
def words(*x):return b"".join(int(i).to_bytes(8,"little",signed=i<0) for i in x)
def idb(s):
    raw=s.encode("ascii");return words(len(raw))+raw.ljust(128,b"\0")
def expected(wire,response):
    req=json.loads(wire);cs=req["candidates"];n=len(cs)
    ids=sorted(c["id"] for c in cs);by={p["id"]:p for p in response["paths"]}
    vals=[];rows={};rankrows={}
    for ordinal,c in enumerate(cs):
        v=by[c["id"]]["values_q32"]
        require(len(v)==len(c["events"])+1,"oracle path length")
        row=idb(c["id"])+words(c["verified"])+bytes.fromhex(c["verification_digest"])+bytes.fromhex(c["support_digest"])+words(c["resource_cost_q32"],c["risk_q32"],c["uncertainty_q32"],c["terminal_q32"],len(c["events"]),ordinal,len(vals),v[0])
        require(len(row)==272,"oracle independent row extent")
        rows[c["id"]]=row
        vals.extend(v)
        rankrows[c["id"]]=words(v[0],c["verified"],c["risk_q32"],c["resource_cost_q32"],c["uncertainty_q32"])
    header=words(n,req["generation"],req["risk_ceiling_q32"],req["resource_budget_q32"])+bytes.fromhex(req["objective_digest"])+bytes.fromhex(req["snapshot_digest"])+idb(req["utility_unit"])+words(prev.RESOURCES.index(req["resource_unit"]),len(vals))
    require(len(header)==248,"oracle header extent")
    rin=words(n,ids.index("abstain"),req["risk_ceiling_q32"],req["resource_budget_q32"])+b"".join(rankrows[i] for i in ids)
    rout=rank.projection_to_rank(response,ids)
    return header+b"".join(rows[i] for i in ids)+words(*vals)+rin+rout
def record(name,wire,init,decode,budget,code,out,abi=0):
    ex={"status":"abi_rejected","abi_status":abi} if abi else {"status":"returned","values":[code]}
    ex["buffers"]=[buffer_observation(0,"readbuf",wire),buffer_observation(1,"mutbuf",out)]
    return {"function":name,"arguments":[{"bytes_hex":wire.hex()},{"bytes_hex":init.hex()},decode,budget],"expected":ex}
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ("oracle-hepta-root","identity","output"):ap.add_argument("--"+n,type=Path,required=True)
    ap.add_argument("--measured-cases",type=Path);ap.add_argument("--bounded-model-cases",type=Path)
    a=ap.parse_args();out=a.output.resolve();out.mkdir(exist_ok=False,parents=True)
    def save(n,x):(out/n).write_text(json.dumps(x,indent=2,sort_keys=True)+"\n")
    start=time.monotonic_ns();rows=own.cases()
    fixtures=[]
    for f,wanted in ((a.measured_cases,"bd8194add358a986354b588eadbcfba8451a459f0fef412064c44ee3df73f336"),(a.bounded_model_cases,"192e5f97376a13ff0320d4b6ff0a36610a152bc6b4e6170ce247efe36a9adac5")):
        if f:
            raw=f.read_bytes();require(hashlib.sha256(raw).hexdigest()==wanted,"exact measured fixture");extras=json.loads(raw);require(len(extras)==6,"six measured cases");rows.extend(extras);fixtures.append(wanted)
    save("original-raw-cases.json",rows)
    subprocess.run([sys.executable,"-B",str(HERE.parent/"hia_ndu_q32_wire_binding_20261224/original_raw_oracle.py"),"--oracle-hepta-root",str(a.oracle_hepta_root.resolve()),"--identity",str(a.identity.resolve()),"--cases",str(out/"original-raw-cases.json"),"--output",str(out/"original-raw-responses.json")],check=True,timeout=120)
    original=json.loads((out/"original-raw-responses.json").read_bytes())
    p=assemble_program((HERE/"q32_rank_owner.hepta").read_bytes());img=emit_program_machine(p,foreign_buffer_exports=MANIFEST)
    obj=out/"rank-owner.o";obj.write_bytes(img.object_bytes);lib=out/"rank-owner.so";compile_program_machine(img,program=p,output=lib,kind="shared",linker="ld");data=lib.read_bytes()
    observations=[];controls=[];native=0;oracle_accepted=0;oracle_refused=0;outside=0;abi_refused=0;sample=None
    with _sealed_native_functions(data,signatures()) as f:
        for c,z in zip(rows,original["rows"],strict=True):
            require(c["id"]==z["id"],"original case order")
            wire=bytes.fromhex(c["wire_hex"]);profile=c["profile"];decode=own.CAPS[profile][3];name=NAMES[profile]
            stage=c["expected"];init=b"\xa5"*OUT
            if stage=="over-foreign-cap":
                abi,code,b=call(f[name],wire,init,decode);native+=1
                require(z["status"]=="refused" and abi==1 and b==init,"actual foreign refusal")
                abi_refused+=1;observations.append({"id":c["id"],"stage":stage,"native_abi":abi,"original_error":z["error"]});continue
            if stage=="outside-profile":
                want=own.SCOPE;require(z["status"]=="returned","outside bounded only")
                outside+=1;exp=init
            elif z["status"]=="returned":
                require(stage=="accepted",(c["id"],stage,z["status"]))
                payload=expected(wire,z["response"]);require(len(payload)<=OUT,"oracle exact output size")
                want=len(payload);exp=payload+init[want:];oracle_accepted+=1
            else:
                require(z["status"]=="refused",(c["id"],z["status"]))
                if c["id"].startswith("measured_usage_"):
                    require(not c["id"].startswith("measured_usage_bounded_model_"),(c["id"],"bounded model unexpectedly refused"))
                    want=4294967011 if "abstain must be" in z["error"] else 4294967010
                else:
                    require(stage!="accepted" and c["error"].lower() in z["error"].lower(),(c["id"],stage,z["error"]))
                    want=c.get("code")
                    if stage=="decoder" and want is None:want=0xffffffff
                    if stage=="numeric":want=4294966940+want
                    require(want is not None,(c["id"],stage,c))
                oracle_refused+=1;exp=init
            abi,code,b=call(f[name],wire,init,decode);native+=1
            require(abi==0 and code==want and b==exp,(c["id"],abi,code,want,"output-sha",hashlib.sha256(b).hexdigest(),hashlib.sha256(exp).hexdigest()))
            if c["id"]=="positive-tie":sample=(name,wire,decode,exp[:want])
            row={"id":c["id"],"profile":profile,"wire_bytes":len(wire),"actual_return":code,"original_status":z["status"],"exact_output":True}
            if z["status"]=="returned" and stage=="accepted":
                r=z["response"];row.update(output_bytes=want,output_sha256=hashlib.sha256(b[:want]).hexdigest(),all_typed_header_candidate_fields=True,all_native_values_exact=True,all_rank_input_output_fields_exact=True,disposition=r["disposition"],advisory_candidate_id=r["advisory_candidate_id"],pareto_candidate_ids=r["pareto_candidate_ids"])
            else:row.update(no_write=True,original_error=z.get("error"),stage=stage)
            observations.append(row)
            # Full native one-shot checked above. Bounded disposable controls use exact output extent to minimize IPC.
            if len(wire)<=14000 and (c["id"] in ("positive-tie","only-abstain","risk-resource","projection-before-later-candidate","missing-abstain","raw-whitespace") or c["id"].startswith("measured_usage_")):
                short_init=b"\xa5"*(want if want<=OUT else 240)
                expected_small=exp[:len(short_init)]
                controls.append(record(name,wire,short_init,decode,STAGE,want,expected_small))
        require(sample is not None,"exact tie sample")
        name,wire,decode,payload=sample
        for label,size,budget,db,want in (("short-output",len(payload)-1,STAGE,decode,4294966963),("zero-output",0,STAGE,decode,4294966963),("stage-budget-less",len(payload),STAGE-1,decode,4294966964),("stage-budget-more",len(payload),STAGE+1,decode,4294966964),("decoder-budget-zero",len(payload),STAGE,0,own.BUDGET)):
            init=b"\xa5"*size;abi,code,b=call(f[name],wire,init,db,budget);native+=1
            require((abi,code,b)==(0,want,init),(label,abi,code,want))
            observations.append({"id":label,"actual_return":code,"no_write":True})
            controls.append(record(name,wire,init,db,budget,want,init))
    save("native-controls.json",controls)
    def batch(label,items,run):
        count=0
        for i in range(0,len(items),4):
            segment=items[i:i+4];r=run(segment)
            require(r["status"]=="returned" and r["termination_confirmed"] and r["report"]["complete"],(label,i,r["status"]))
            for w,g in zip(segment,r["report"]["observations"],strict=True):
                require(not g.get("mismatch",False) and {k:g[k] for k in w["expected"]}==w["expected"],(label,i,g["status"]))
            save(f"{label}-{i}.json",r);count+=len(segment)
        return count
    disposable=batch("native",controls,lambda x:run_native_batch(data,signatures(),x,timeout_ms=60000,memory_bytes=512<<20,foreign_buffer_exports=MANIFEST))
    vmcontrols=[c for c in controls if c["function"]==NAMES[own.P128] and len(c["arguments"][0]["bytes_hex"])<4500][:6]
    vm=batch("vm",vmcontrols,lambda x:run_reference_batch(p,x,timeout_ms=60000,memory_bytes=512<<20,foreign_buffer_exports=MANIFEST))
    report={"schema":"hepta.hia.experimental.ndu-q32-native-rank-owner.v1","authority":"DENY_ALL","status":"completed","core_sha256":p.sha256,"object_sha256":img.sha256,"linked_sha256":hashlib.sha256(data).hexdigest(),"actual_native_calls":native,"genuine_original_accepted_exact":oracle_accepted,"genuine_original_refused_exact":oracle_refused,"outside_bounded_only":outside,"actual_foreign_refused":abi_refused,"disposable_native":disposable,"bounded_vm":vm,"measured_case_file_sha256":fixtures,"original_identity":original["original_identity"],"original_binary_sha256":original["binary_sha256"],"original_build_receipt_sha256":original["build_receipt_sha256"],"observations":observations,"wall_ns":time.monotonic_ns()-start,"scope":"one Direct native HIA-owned raw-input execution, native candidate/path/stable order/rank binary output; original Rust only independent off-path comparison; no digest, response, selfhost module link or runtime/adoption authority"}
    save("report.json",report);print(json.dumps(report,indent=2,sort_keys=True))
if __name__=="__main__":main()
