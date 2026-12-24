"""Actual four-object linked native allocator tests, separate test-only observer."""
from pathlib import Path
import argparse,importlib.util,json,subprocess,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
PREV=HERE.parent/"hia_ndu_q32_final_response_owner_20261224";sys.path.insert(0,str(PREV))
sp=importlib.util.spec_from_file_location("final_owner_test",PREV/"qualify.py");q=importlib.util.module_from_spec(sp);sp.loader.exec_module(q)
from modules import SelectedModules,emit,link,sha
from selection import invoke_raw,signatures
from hepta.hia_agent_runner import _sealed_native_functions
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("module-folder","cases","original","output"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--literal-split",action="store_true");a=p.parse_args();out=a.output.resolve();out.mkdir(exist_ok=False,parents=True)
    source=(PREV/"q32_final_response_owner.hepta").read_bytes()
    if a.literal_split:
        from split_literal import split
        source,_,_=split(source)
    program,objects,receipt,_=emit(source)
    normal=tuple((a.module_folder/f"module-set.so.part-{i}.o").read_bytes() for i in range(len(objects)))
    q.require(objects==normal,"all complete exact normal module objects retained")
    linked=(a.module_folder/"module-set.so").read_bytes()
    manifest=(a.module_folder/"selected-module-set.json").read_bytes()
    selected=SelectedModules(manifest,sha(manifest),source,objects,linked);binding=selected.binding
    observer=HERE.parent/"hia_ndu_q32_native_rank_owner_20261224/allocator_observer.c"
    shim=out/"allocator.o";subprocess.run(["cc","-O2","-fPIC","-c",str(observer),"-o",str(shim)],check=True,timeout=30)
    data,lo=link(objects,out,name="observer.so",observer=shim)
    ss={**signatures(),**{x:{"params":["u64"] if x=="observer_configure" else [],"returns":["u64"]} for x in ("observer_configure","observer_attempts","observer_successes","observer_frees","observer_live","observer_peak")}}
    rows=json.loads(a.cases.read_bytes());oracle={r["id"]:r for r in json.loads(a.original.read_bytes())["rows"]};observations=[]
    raw=bytes.fromhex(next(r for r in rows if r["id"]=="only-abstain")["wire_hex"]);init=b"\xa5"*q.OUT
    failure={4294966891,4294966901,4294966931,4294966962,q.own.ALLOC}
    with _sealed_native_functions(data,ss) as t:
        def run(profile,wire,fail,expect,label,budget=q.BUDGET,identity=binding,payload=None):
            q.require(t["observer_configure"](fail)==0,"prior retained allocator state")
            abi,code,output=invoke_raw(t[q.PROFILE_NAMES[profile]],wire,init,identity,q.own.CAPS[profile][3],budget)
            got=[t[x]() for x in ("observer_attempts","observer_successes","observer_frees","observer_live","observer_peak")]
            q.require(abi==0 and code in expect and got[1]==got[2] and got[3]==0 and got[4]<=q.BUDGET+q.own.CAPS[profile][3],(label,profile,fail,abi,code,got))
            if fail:q.require(got[0]==fail and got[1]==fail-1 and output==init,"actual failed allocation stops no-write")
            if payload is not None:q.require(output==payload+init[len(payload):],"actual normal module response semantics with explicit normal binding")
            else:q.require(output==init,"actual no-write module refusal")
            observations.append({"id":label,"profile":profile,"wire_bytes":len(wire),"injected_failure":fail,"status":code,"attempts":got[0],"successes":got[1],"frees":got[2],"live":got[3],"peak":got[4],"no_write":output==init})
            return got[0]
        for profile in q.PROFILE_NAMES:
            payload=q.expected(oracle["only-abstain"]["response"],binding)
            n=run(profile,raw,0,{len(payload)},"normal-single",payload=payload)
            for i in range(1,n+1):run(profile,raw,i,failure,"actual-module-allocation-failure")
        for name in ("full-owner-exact-1m","full-owner-eight-horizon512"):
            wire=bytes.fromhex(next(r for r in rows if r["id"]==name)["wire_hex"]);payload=q.expected(oracle[name]["response"],binding)
            run(q.own.P1M,wire,0,{len(payload)},name,payload=payload)
        for profile in q.PROFILE_NAMES:
            run(profile,b"{",0,{0xffffffff},"malformed")
            run(profile,raw,0,{4294966894},"strict-budget",q.BUDGET-1)
            run(profile,raw,0,{4294966893},"invalid-binding",identity=bytes(96))
    report={"schema":"hepta.hia.experimental.ndu-direct-modules-allocation.v1","authority":"DENY_ALL","normal_object_set":receipt["object_set_sha256"],"normal_selected_manifest_sha256":selected.manifest_sha256,"observer_source_sha256":sha(observer.read_bytes()),"observer_image_sha256":sha(data),"observer_link":lo,"actual_native_observations":observations,"scope":"actual four independently emitted exact module objects linked with local test observer; binds normal selected module digest not observer identity, no production allocator replacement"}
    (out/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps({k:v for k,v in report.items() if k!="actual_native_observations"},indent=2,sort_keys=True))
if __name__=="__main__":main()
