"""Independent actual allocator-failure control on exact native owned object."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location("owner_test",HERE/"qualify.py");q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_agent_runner import _sealed_native_functions
from hepta.hia_json_decode_native import arena_sizes
from hepta.hia_program_runtime import _Machine,_Owner,_View
def require(x,msg):
    if not x:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("output",type=Path);ap.add_argument("object",type=Path);ap.add_argument("requests",type=Path);a=ap.parse_args()
    a.output.mkdir(exist_ok=False,parents=True);raw=(HERE/"q32_owned_wire.hepta").read_bytes();p=assemble_program(raw)
    img=emit_program_machine(p,foreign_buffer_exports=q.MANIFEST)
    require(a.object.read_bytes()==img.object_bytes,"actual normal emitted object mismatch")
    shim=a.output/"allocator.o";lib=a.output/"owner-test-only.so"
    subprocess.run(["cc","-fPIC","-O2","-c",str(HERE/"allocator_observer.c"),"-o",str(shim)],check=True,timeout=30)
    subprocess.run(["ld","-shared","--wrap=calloc","--wrap=free","-o",str(lib),str(a.object.resolve()),str(shim)],check=True,timeout=30)
    ss={**q.signatures(),**{n:{"params":args,"returns":["u64"]} for n,args in
      (("observer_configure",["u64"]),("observer_attempts",[]),("observer_successful",[]),("observer_freed",[]),("observer_live",[]),("observer_requested",["u64"]))}}
    rows=json.loads(a.requests.read_bytes());wire=bytes.fromhex(next(r for r in rows if r["id"]=="only-abstain")["wire_hex"])
    obser=[]
    with _sealed_native_functions(lib.read_bytes(),ss) as t:
        def observe(label,profile,raw,budget,fail,expected,attempts,success):
            require(t["observer_configure"](fail)==0,"actual prior allocation leak")
            initial=b"\xa5"*240
            abi,status,output=q.borrowed(t[profile],raw,initial,1,0,budget)
            require(abi==0 and status==expected,(label,profile,abi,status,expected))
            if expected>=q.PROFILE_ERROR:require(output==initial,"actual allocation/decoder refusal wrote output")
            got=(t["observer_attempts"](),t["observer_successful"](),t["observer_freed"](),t["observer_live"]())
            require(got==(attempts,success,success,0),(label,got))
            asked=[t["observer_requested"](i) for i in range(2)]
            _,nodes,depth,_=q.CAPS[profile];sizes=arena_sizes(len(raw),nodes,depth)
            require(asked[:attempts]==list(sizes)[:attempts] and all(x==0 for x in asked[attempts:]),(label,asked,sizes))
            obser.append({"id":label,"profile":profile,"wire_bytes":len(raw),"first_or_second_calloc_failure":fail,"attempts":got[0],
             "successful_allocations":got[1],"freed_nonnull":got[2],"live_bytes":got[3],"requested_bytes":asked,"native_status":status,
             "no_write_refusal":expected>=q.PROFILE_ERROR})
        for profile in q.CAPS:
            _,nodes,depth,cap=q.CAPS[profile];sizes=arena_sizes(len(wire),nodes,depth)
            observe("normal",profile,wire,cap,0,240,2,2)
            observe("fail-first",profile,wire,cap,1,q.ALLOC,1,0)
            observe("fail-second",profile,wire,cap,2,q.ALLOC,2,1)
            observe("budget-one-less",profile,wire,sum(sizes)-1,0,q.BUDGET,0,0)
            observe("budget-exact",profile,wire,sum(sizes),0,240,2,2)
            observe("invalid-decoder",profile,b"{",cap,0,0xffffffff,2,2)
        large=bytes.fromhex(next(r for r in rows if r["id"]=="full-owner-exact-1m")["wire_hex"])
        observe("full-exact-1m",q.P1M,large,q.CAPS[q.P1M][3],0,240,2,2)
    vm=[]
    f=next(f for f in p.as_dict()["functions"] if f["name"]==q.P128)
    for fail in (1,2):
        machine=_Machine(p,10_000_000,16*1024*1024,fail,256)
        src=_Owner(-1,bytearray(wire));dst=_Owner(-2,bytearray(b"\xa5"*240))
        vsrc=_View(src,False);vdst=_View(dst,True)
        values=machine.invoke(f,[vsrc,vdst,1,0,q.CAPS[q.P128][3]])
        require(values==[q.ALLOC] and bytes(dst.data)==b"\xa5"*240 and not machine.owners and machine.loans_started==machine.loans_ended,"actual VM deterministic allocation failure cleanup")
        ledger=machine.report(q.P128,"returned",values=values,external_roots=(src,dst))
        vm.append({"fail_at":fail,"values":values,"ledger":ledger,"no_write":True})
    report={"schema":"hepta.hia.experimental.ndu-q32-owned-allocation.v1","status":"completed","authority":"DENY_ALL",
        "exact_normal_object_sha256":img.sha256,"test_only_allocator_linked_image_sha256":sha(lib.read_bytes()),
        "observer_source_sha256":sha((HERE/"allocator_observer.c").read_bytes()),"actual_native_allocator_observations":obser,
        "actual_vm_allocation_failures":vm,"scope":"separate test-only actual native image allocator import fail injection; unchanged normal emitted HIA user code and existing VM; no production allocator replacement"}
    (a.output/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(json.dumps(report,indent=2,sort_keys=True))
if __name__=="__main__":main()
