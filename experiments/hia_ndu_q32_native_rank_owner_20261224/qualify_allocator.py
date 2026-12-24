"""Independent exact normal object linked only for actual allocation fault/custody tests."""
from pathlib import Path
import argparse,hashlib,json,subprocess,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
import importlib.util
spec=importlib.util.spec_from_file_location("rank_owner_test",HERE/"qualify.py");q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_agent_runner import _sealed_native_functions
from hepta.hia_program_runtime import _Machine,_Owner,_View

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("object","cases","output"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();out=a.output.resolve();out.mkdir(exist_ok=False,parents=True)
    program=assemble_program((HERE/"q32_rank_owner.hepta").read_bytes());image=emit_program_machine(program,foreign_buffer_exports=q.MANIFEST)
    q.require(a.object.read_bytes()==image.object_bytes,"exact normal compiled object mismatch")
    shim=out/"allocator.o";lib=out/"observer.so"
    subprocess.run(["cc","-O2","-fPIC","-c",str(HERE/"allocator_observer.c"),"-o",str(shim)],check=True,timeout=30)
    subprocess.run(["ld","-shared","--wrap=calloc","--wrap=free","-o",str(lib),str(a.object.resolve()),str(shim)],check=True,timeout=30)
    ss={**q.signatures(),**{x:{"params":["u64"] if x=="observer_configure" else [],"returns":["u64"]} for x in ("observer_configure","observer_attempts","observer_successes","observer_frees","observer_live","observer_peak")}}
    rows=json.loads(a.cases.read_bytes());observations=[];vm=[]
    wire=bytes.fromhex(next(r for r in rows if r["id"]=="only-abstain")["wire_hex"]);init=b"\xa5"*q.OUT
    with _sealed_native_functions(lib.read_bytes(),ss) as t:
        def run(profile,raw,fail,expect,label,stage=q.STAGE):
            q.require(t["observer_configure"](fail)==0,"prior allocation not fully cleaned")
            abi,code,data=q.call(t[q.NAMES[profile]],raw,init,q.own.CAPS[profile][3],stage)
            got=[t[x]() for x in ("observer_attempts","observer_successes","observer_frees","observer_live","observer_peak")]
            q.require(abi==0 and code in expect and got[1]==got[2] and got[3]==0 and got[4]<=q.STAGE+q.own.CAPS[profile][3],(label,profile,fail,abi,code,got))
            if fail:q.require(got[0]==fail and got[1]==fail-1 and data==init,"all actual failed allocations stop and no-write")
            observations.append({"id":label,"profile":profile,"wire_bytes":len(raw),"injected_failure":fail,"return":code,"attempts":got[0],"successes":got[1],"frees":got[2],"live":got[3],"peak":got[4],"no_write":data==init})
            return got[0]
        for profile in q.NAMES:
            n=run(profile,wire,0,{656},"normal-single")
            for i in range(1,n+1):run(profile,wire,i,{4294966962,q.own.ALLOC},"actual-allocation-failure")
        for name,expected in (("full-owner-exact-1m",None),("full-owner-eight-horizon512",None)):
            raw=bytes.fromhex(next(r for r in rows if r["id"]==name)["wire_hex"])
            # Exact success size independently from original canonical accepted structure.
            req=json.loads(raw);n=len(req["candidates"]);values=sum(len(c["events"])+1 for c in req["candidates"])
            run(q.own.P1M,raw,0,{248+272*n+8*values+32+40*n+32+16*n},name)
        for profile in q.NAMES:
            run(profile,b"{",0,{0xffffffff},"malformed")
            run(profile,wire,0,{4294966964},"stage-budget",q.STAGE-1)
    # VM verifies representative allocation-failure cleanups within ordinary heap limits.
    f=next(f for f in program.as_dict()["functions"] if f["name"]==q.NAMES[q.own.P128])
    for fail in (1,2,3,7):
        m=_Machine(program,10_000_000,16*1024*1024,fail,256)
        src=_Owner(-1,bytearray(wire));dst=_Owner(-2,bytearray(init))
        values=m.invoke(f,[_View(src,False),_View(dst,True),q.own.CAPS[q.own.P128][3],q.STAGE])
        q.require(values[0] in (4294966962,q.own.ALLOC) and bytes(dst.data)==init and not m.owners and m.loans_started==m.loans_ended,"actual VM allocation cleanup")
        vm.append({"fail":fail,"values":values,"ledger":m.report(q.NAMES[q.own.P128],"returned",values=values,external_roots=(src,dst))})
    report={"schema":"hepta.hia.experimental.ndu-rank-owner-allocation.v1","authority":"DENY_ALL","object_sha256":image.sha256,"observer_image_sha256":hashlib.sha256(lib.read_bytes()).hexdigest(),"actual_native_observations":observations,"actual_vm":vm}
    (out/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,indent=2,sort_keys=True))
if __name__=="__main__":main()
