"""Exact normal final response object, test-only actual native allocation failure observer."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,subprocess,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
sp=importlib.util.spec_from_file_location("final_owner_test",HERE/"qualify.py");q=importlib.util.module_from_spec(sp);sp.loader.exec_module(q)
from selection import SelectedArtifact,invoke_raw,signatures
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_agent_runner import _sealed_native_functions
from hepta.hia_program_runtime import _Machine,_Owner,_View

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("object","linked","manifest","cases","original","output"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();out=a.output.resolve();out.mkdir(exist_ok=False,parents=True)
    source=(HERE/"q32_final_response_owner.hepta").read_bytes();program=assemble_program(source);image=emit_program_machine(program,foreign_buffer_exports=q.MANIFEST)
    q.require(a.object.read_bytes()==image.object_bytes,"normal exact actual object mismatch")
    manifest=a.manifest.read_bytes();selected=SelectedArtifact(manifest,q.sha(manifest),source,image.object_bytes,a.linked.read_bytes());binding=selected.binding
    observer=HERE.parent/"hia_ndu_q32_native_rank_owner_20261224/allocator_observer.c"
    shim=out/"allocator.o";lib=out/"observer.so"
    subprocess.run(["cc","-O2","-fPIC","-c",str(observer),"-o",str(shim)],check=True,timeout=30)
    subprocess.run(["ld","-shared","--wrap=calloc","--wrap=free","-o",str(lib),str(a.object.resolve()),str(shim)],check=True,timeout=30)
    ss={**signatures(),**{x:{"params":["u64"] if x=="observer_configure" else [],"returns":["u64"]} for x in ("observer_configure","observer_attempts","observer_successes","observer_frees","observer_live","observer_peak")}}
    rows=json.loads(a.cases.read_bytes());oracle={r["id"]:r for r in json.loads(a.original.read_bytes())["rows"]};observations=[];vm=[]
    wire=bytes.fromhex(next(r for r in rows if r["id"]=="only-abstain")["wire_hex"]);init=b"\xa5"*q.OUT
    failure={4294966891,4294966901,4294966931,4294966962,q.own.ALLOC}
    with _sealed_native_functions(lib.read_bytes(),ss) as t:
        def run(profile,raw,fail,expect,label,budget=q.BUDGET,identity=binding,payload=None):
            q.require(t["observer_configure"](fail)==0,"prior retained allocator state")
            abi,code,data=invoke_raw(t[q.PROFILE_NAMES[profile]],raw,init,identity,q.own.CAPS[profile][3],budget)
            got=[t[x]() for x in ("observer_attempts","observer_successes","observer_frees","observer_live","observer_peak")]
            q.require(abi==0 and code in expect and got[1]==got[2] and got[3]==0 and got[4]<=q.BUDGET+q.own.CAPS[profile][3],(label,profile,fail,abi,code,got))
            if fail:q.require(got[0]==fail and got[1]==fail-1 and data==init,"actual failed allocations stop and no-write")
            if payload is not None:q.require(data==payload+init[len(payload):],"exact test-only normal response semantics")
            else:q.require(data==init,"actual no-write refusal")
            observations.append({"id":label,"profile":profile,"wire_bytes":len(raw),"injected_failure":fail,"return":code,"attempts":got[0],"successes":got[1],"frees":got[2],"live":got[3],"peak":got[4],"no_write":data==init})
            return got[0]
        for profile in q.PROFILE_NAMES:
            payload=q.expected(oracle["only-abstain"]["response"],binding)
            n=run(profile,wire,0,{len(payload)},"normal-single",payload=payload)
            for i in range(1,n+1):run(profile,wire,i,failure,"actual-allocation-failure")
        for name in ("full-owner-exact-1m","full-owner-eight-horizon512"):
            raw=bytes.fromhex(next(r for r in rows if r["id"]==name)["wire_hex"])
            payload=q.expected(oracle[name]["response"],binding)
            run(q.own.P1M,raw,0,{len(payload)},name,payload=payload)
        for profile in q.PROFILE_NAMES:
            run(profile,b"{",0,{0xffffffff},"malformed")
            run(profile,wire,0,{4294966894},"response-budget",q.BUDGET-1)
            run(profile,wire,0,{4294966893},"binding-refusal",identity=bytes(96))
    f=next(f for f in program.as_dict()["functions"] if f["name"]==q.PROFILE_NAMES[q.own.P128])
    for fail in (1,2,3,7):
        m=_Machine(program,10_000_000,16*1024*1024,fail,256)
        a0=_Owner(-1,bytearray(wire));a1=_Owner(-2,bytearray(init));a2=_Owner(-3,bytearray(binding))
        values=m.invoke(f,[_View(a0,False),_View(a1,True),_View(a2,False),q.own.CAPS[q.own.P128][3],q.BUDGET])
        q.require(values[0] in failure and bytes(a1.data)==init and not m.owners and m.loans_started==m.loans_ended,"actual VM allocation cleanup")
        vm.append({"fail":fail,"values":values,"ledger":m.report(q.PROFILE_NAMES[q.own.P128],"returned",values=values,external_roots=(a0,a1,a2))})
    report={"schema":"hepta.hia.experimental.ndu-final-response-owner-allocation.v1","authority":"DENY_ALL","normal_object_sha256":image.sha256,"normal_selected_manifest":selected.manifest_sha256,"observer_image_sha256":q.sha(lib.read_bytes()),"observer_source_sha256":q.sha(observer.read_bytes()),"actual_native_observations":observations,"actual_vm":vm,"scope":"test-only observer; provider binding intentionally from normal exact selected artifact, observer identity is never substituted"}
    (out/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,indent=2,sort_keys=True))
if __name__=="__main__":main()
