"""Development only: historical B3 bytes, never admitting a current cold chain."""
from pathlib import Path
import argparse,json,struct,time
from tools.qualify_hia_hcl2_experimental import (
    SOURCE,ROOT,DEFINITION,packet,cold_target,digest)
from tools.qualify_hia_selfhost import compile_stage
from experiments.hia_hcl2_finite_self_emission_20261224.self_emit import (
    invoke,link_packet,payload_descriptor,native_target,LIMIT,LINK_LIMIT,LINK_WORK,INVALID,SHORT)

SHA="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
SOURCE_SHA="30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35"
def require(x,m):
    if not x:raise RuntimeError(m)
def wire(path):return json.loads(path.read_text())
def main(out,B3,OLD_REPORT,ROG,B3_RECEIPT):
    original=B3.read_bytes();oldraw=OLD_REPORT.read_bytes();rograw=ROG.read_bytes();receipt_raw=B3_RECEIPT.read_bytes()
    require(digest(oldraw)=="76f404bbd2254cddc92f8ba7a4266fe276b9a061966920f66820b475e3c87a65"
        and digest(rograw)=="1371dba9267c19d79ed8aefa0a17b93e208962cf1af51c977f25107d3367a3a4"
        and digest(receipt_raw)=="353108cb3da781d174e74eadaf19969cff055fb4c1fccc69cc42db81eabd193d",
        "Exact historical receipt identities required")
    old=json.loads(oldraw);rog=json.loads(rograw);receipt=json.loads(receipt_raw)
    require(digest(original)==SHA and len(original)==628108 and old["status"]=="FAIL" and old["returncode"]==-9,"Historical physical copy and failed overall Dot gate")
    require(receipt["status"]=="returned" and receipt["abi_status"]==0 and receipt["source_unchanged"] is True and receipt["forbidden_compiler_modules_loaded"]==[] and receipt["produced_sha256"]==receipt["artifact_sha256"]==SHA and receipt["input_sha256"]==SOURCE_SHA,"Original actual local B3 generation receipt")
    h=[r for r in rog["generations"] if r["label"]=="B3"]
    require(len(h)==1 and h[0]["produced_sha256"]==SHA and h[0]["input_sha256"]==SOURCE_SHA and rog["nested_all_checks_true"] is True and rog["status"]=="COLD_SELFHOST_REPLAY_PASS","Historical independent ROG exact binary match")
    require(digest((ROOT/"examples/hia_bootstrap/selfhost.hepta").read_bytes())==SOURCE_SHA,"Selected HCL2 development compiler source identity")
    out.mkdir(exist_ok=False,parents=True)
    raw_sources={role:(ROOT/path).read_bytes() for role,path in SOURCE.items()}
    packets={role:packet(role,raw) for role,raw in raw_sources.items()}
    images={};receipts={};obs=[];emitted={};linked={};successor={}
    def record(phase,role,row):
        obs.append({"phase":phase,"role":role,**row})
        (out/"progress.json").write_text(json.dumps(obs,indent=2,sort_keys=True)+"\n")
        print(phase,role,row["status"],row.get("output_sha256"),flush=True)
    for role,raw in raw_sources.items():
        started=time.monotonic_ns()
        try: path,r=compile_stage(out,"historical-"+role,B3,raw)
        except AssertionError as e:
            print("ACTUAL ORIGINAL NATIVE COMPILER REFUSAL",role,e,flush=True);raise
        image=path.read_bytes();images[role]=(image,digest(image));receipts[role]={k:r[k] for k in ["status","artifact_sha256","input_sha256","input_bytes","abi_status","core_u32","forbidden_compiler_modules_loaded","source_unchanged","produced_sha256","produced_bytes","wall_elapsed_ns"]}
        print("native B3 compile historical",role,len(image),digest(image),time.monotonic_ns()-started,flush=True)
    der=wire(ROOT/"experiments/hia_hcl2_explicit_v9_20261224/linker-derivation.json")
    with cold_target(*images["producer"]) as p0,cold_target(*images["linker"]) as l0:
        for role,(raw,entry) in packets.items():
            r,obj=invoke(p0,raw,LIMIT,LIMIT,c_abi=True);record("historical_B3_P0",role,r)
            require(obj is not None and digest(obj)==DEFINITION[role][4],"Expected exact native P object")
            emitted[role]=obj
            (out/(role+".P0.o")).write_bytes(obj)
        for role,(_,entry) in packets.items():
            raw=link_packet([emitted[role]],entry,der)
            r,payload=invoke(l0,raw,LINK_LIMIT,LINK_WORK,c_abi=True);record("historical_B3_L0",role,r)
            require(payload is not None and digest(payload)==DEFINITION[role][5],"Expected exact native L payload")
            linked[role]=(payload,payload_descriptor(payload,der))
            (out/(role+".L0.payload")).write_bytes(payload)
        with native_target(*linked["producer"]) as p1,native_target(*linked["linker"]) as l1:
            for role,(raw,entry) in packets.items():
                r,obj=invoke(p1,raw,LIMIT,LIMIT,flat=True);record("P1",role,r)
                require(obj==emitted[role] and r["scratch_sha256"]==next(x["scratch_sha256"] for x in obs if x["phase"]=="historical_B3_P0" and x["role"]==role),"Actual successor exact P1 object & scratch")
                r,payload=invoke(l1,link_packet([obj],entry,der),LINK_LIMIT,LINK_WORK,flat=True);record("L1",role,r)
                require(payload==linked[role][0] and r["scratch_sha256"]==next(x["scratch_sha256"] for x in obs if x["phase"]=="historical_B3_L0" and x["role"]==role),"Actual successor exact L1 payload & scratch")
                successor[role]=(payload,payload_descriptor(payload,der))
            wirep,entry=packets["producer"]
            oldp=b"HIACOLN1"+struct.pack("<Q",1)+wirep[16:]
            wrongp=wirep[:8]+struct.pack("<Q",3)+wirep[16:]
            for label,raw,cap in (("old-object",oldp,LIMIT),("wrong-object-version",wrongp,LIMIT),("short-object-output",wirep,64)):
                a,x=invoke(p0,raw,cap,LIMIT,c_abi=True);b,y=invoke(p1,raw,cap,LIMIT,flat=True);record("P0_refusal",label,a);record("P1_refusal",label,b)
                require(x is None and y is None and a["status"]==b["status"] and a["status"] in (INVALID,SHORT),"Actual producer refusal")
            good=link_packet([emitted["producer"]],entry,der)
            oldl=link_packet([emitted["producer"]],entry,der,magic=der["old_magic"],version=1)
            wrongl=good[:24]+struct.pack("<Q",1)+good[32:]
            badentry=link_packet([emitted["producer"]],packets["linker"][1],der)
            for label,raw,cap in (("old-link",oldl,LINK_LIMIT),("wrong-link-version",wrongl,LINK_LIMIT),("wrong-entry",badentry,LINK_LIMIT),("short-link",good,64)):
                a,x=invoke(l0,raw,cap,LINK_WORK,c_abi=True);b,y=invoke(l1,raw,cap,LINK_WORK,flat=True);record("L0_refusal",label,a);record("L1_refusal",label,b)
                require(x is None and y is None and a["status"]==b["status"] and a["status"] in (INVALID,SHORT),"Actual linker refusal")
    with native_target(*successor["producer"]) as p2,native_target(*successor["linker"]) as l2:
        wirep,entry=packets["producer"]
        r,obj=invoke(p2,wirep,LIMIT,LIMIT,flat=True);record("P2", "producer",r);require(obj==emitted["producer"],"P2 fixed point")
        r,payload=invoke(l2,link_packet([obj],entry,der),LINK_LIMIT,LINK_WORK,flat=True);record("L2","producer",r);require(payload==linked["producer"][0],"L2 fixed point")
    require(B3.read_bytes()==original and OLD_REPORT.read_bytes()==oldraw and ROG.read_bytes()==rograw and B3_RECEIPT.read_bytes()==receipt_raw and all((ROOT/SOURCE[k]).read_bytes()==v for k,v in raw_sources.items()),"All historical and source bytes preserved")
    require(len(obs)==24,"Actual24")
    report={"schema":"hepta.hia.experimental.historical-b3-hcl2-compatibility.v1","authority":"DENY_ALL","status":"ACTUAL_HISTORICAL_BYTE_COMPATIBILITY_PASS","current_matching_cold_admitted":False,"local_original_overall_cold_status":"FAIL","local_original_overall_exit":-9,"historical_rog_source":rog["source_commit"],"historical_rog_report_sha256":digest(rograw),"historical_local_report_sha256":digest(oldraw),"historical_local_b3_receipt_sha256":digest(receipt_raw),"physical_B3_sha256":SHA,"compiler_source_sha256":SOURCE_SHA,"selected_hcl2_source_sha256":{k:digest(v) for k,v in raw_sources.items()},"actual_native_compile_receipts":receipts,"actual_native_observations":obs,"native_calls":len(obs),"native_refusals":14,"production_activated":False,"host_codegen_used":False}
    (out/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k not in ("actual_native_observations","actual_native_compile_receipts")},sort_keys=True),flush=True)
if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("output","compiler","failed-local-cold","historical-rog-report","local-b3-receipt"):
        parser.add_argument("--"+name,type=Path,required=True)
    a=parser.parse_args();main(a.output.resolve(),a.compiler.resolve(),a.failed_local_cold.resolve(),a.historical_rog_report.resolve(),a.local_b3_receipt.resolve())
