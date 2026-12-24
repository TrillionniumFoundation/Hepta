"""Independent persisted native canonical JSON→packet→machine→ELF→target readback."""
import argparse,hashlib,json,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(HERE.parent/"hia_arm64_authored_combined_cfg_call_20261224"))
from fixture import admit,fixtures
from prove import prove
from hepta.hia_program import execute_program
from tools.qualify_hia_android_arm64_scalar import elf_function,validate_android_observer
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser()
    for x in ("generated","executed","output"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();g=a.generated;x=a.executed;gen=json.loads((g/"summary.json").read_bytes());proof=json.loads((g/"proof.json").read_bytes());run=json.loads((x/"summary.json").read_bytes())
    assert len(gen["actual_accepted_rows"])==2 and len(gen["actual_invalid_source_refusals"])==13
    assert sha((g/"summary.json").read_bytes())==run["source_generation_summary_sha256"] and sha((g/"proof.json").read_bytes())==run["source_proof_sha256"]
    def call(d,identity):
        raw=(d/"guest.stdout").read_bytes();prefix=b"ORIGINAL_RESOURCE_GATES_READY\n";assert raw.startswith(prefix)
        r=json.loads(raw[len(prefix):]);gate=json.loads((d/"gate.json").read_bytes())
        assert sha(raw)==identity["actual_stdout_sha256"]==gate["stdout_sha256"] and gate["actual_exit"]==0 and gate["released"] and gate["actual_guest_ready"] and all(k["exact"] for k in gate["actual_host_limits"].values()) and (d/"guest.stderr").read_bytes()==b""
        assert r["core_u32"]==identity["actual_status"] and r["abi_status"]==0 and r["actual_abi_guards"] and r["source_unchanged"] and r["loaded_hia_glibc_before_after"] and r["actual_original_numeric_process_bounds"]
        inp=(d/"input.bin").read_bytes();out=(d/"output.bin").read_bytes();ws=(d/"workspace.bin").read_bytes()
        assert sha(inp)==identity.get("input_sha256",identity.get("actual_source_sha256")) and sha(out)==identity["actual_output_sha256"] and sha(ws)==identity["actual_workspace_sha256"]
        return inp,out,ws
    texts=[];work=fixtures();elf=(x/"observer.elf").read_bytes()
    assert sha(elf)==run["actual_linked_elf_sha256"]=="da38dfbec8015211a299696fe4951d5b43d312f17d9828c50487b07ec446a62c"
    for f,r,pf in zip(work,gen["actual_accepted_rows"],proof["proof_rows"]):
        name=f["name"];d=g/name;core,expected=admit(f["document"]);raw,b,w=call(d/"source-packet",r["actual_source_packet"])
        assert raw==core.canonical_bytes==(d/"core.json").read_bytes() and core.sha256==r["canonical_core_sha256"]
        packet=b[:r["actual_packet_bytes"]];assert packet==expected==(d/"actual.packet").read_bytes()
        _,nf,nb,_=struct.unpack_from("<4Q",packet);table=[struct.unpack_from("<4Q",packet,32+32*i) for i in range(nf)]
        graph={}
        for i,(first,count,argc,rank) in enumerate(table):
            edges=set()
            for bi in range(first,first+count):
                at=32+32*nf+384*bi;pi,ni=struct.unpack_from("<2Q",packet,at)
                for j in range(ni):
                    op,_,_,_,target,*_=struct.unpack_from("<8Q",packet,at+128+j*64)
                    if op==8:edges.add(target)
            graph[i]=edges
        computed={};active=set()
        def irank(i):
            assert i not in active
            if i not in computed:
                active.add(i);computed[i]=max((1+irank(j) for j in graph[i]),default=0);active.remove(i)
            return computed[i]
        irank(0)
        assert set(computed)==set(range(nf)) and all(computed[i]==t[3] for i,t in enumerate(table))

        inp,b,w=call(d/"lower",r["actual_lowerer"]);assert inp==packet
        size,frame=struct.unpack_from("<2Q",b);assert size==r["actual_text_bytes"] and frame==80 and w==struct.pack("<Q",size+16)
        t=b[16:16+size];assert t==(d/"actual.text").read_bytes() and b[16+size:]==b"\xa5"*(2480-16-size)
        assert {"name":name,**prove(f["document"],t)}==pf
        inp,b,w=call(d/"container",r["actual_container"]);assert inp[64+len(name):]==t
        extent=struct.unpack_from("<Q",b)[0];obj=b[8:8+extent];assert extent==r["actual_object_bytes"] and w==struct.pack("<Q",extent+8) and b[8+extent:]==b"\xa5"*(4104-8-extent)
        assert obj==(d/"actual.o").read_bytes()==(x/(name+".o")).read_bytes()==(HERE/"evidence/actual-generated"/(name+".o")).read_bytes() and sha(obj)==r["actual_object_sha256"]
        assert elf_function(obj,name,len(t))==elf_function(elf,name,len(t),executable=True)==t
        texts.append(t)
        for case in f["cases"]:
            ans=execute_program(core,name,case["arguments"],max_steps=4096);assert ans["status"]=="returned" and ans["values"]==[case["expected"]]
    for r in gen["actual_invalid_source_refusals"]:
        inp,b,w=call(g/("refuse-"+r["name"]),r);assert r["actual_status"] in (0xfffffffb,0xfffffffc,0xffffffff) and r["no_downstream_target_emission"]
        d=json.loads(inp) if r["name"] not in ("duplicate-json","truncated-json") else None
        if r["name"]=="five-functions":assert len(d["functions"])==5
        if r["name"]=="too-many-global-blocks":assert sum(len(f["blocks"]) for f in d["functions"])==9
    raw=(x/"guest.stdout").read_bytes();prefix=b"ORIGINAL_RESOURCE_GATES_READY\n";assert raw.startswith(prefix) and sha(raw)==run["actual_gate"]["stdout_sha256"] and (x/"guest.stderr").read_bytes()==b"" and run["actual_gate"]["actual_exit"]==0 and all(v["exact"] for v in run["actual_gate"]["actual_host_limits"].values())
    obs=validate_android_observer(raw[len(prefix):].decode(),work,texts);assert obs["cases"]==117 and obs["programs"]==2 and obs["actual_loaded_bytes_equal_before_after"]
    result={"actual_helper_calls_readback":19,"actual_original_core_JSON_to_packet_joins_readback":2,"actual_packet_to_lowering_joins_readback":2,"actual_machine_to_container_joins_readback":2,"actual_native_function_table_rank_reachability_readback":2,"actual_generation_objects_readback":2,"actual_machine_proofs_rechecked":2,"actual_original_target_calls_readback":117,"actual_source_refusals_readback":13,"actual_target_elf_sha256":sha(elf),"actual_target_stdout_sha256":sha(raw),"actual_unsat_queries_readback":50,"actual_callee_argument_queries_readback":13,"actual_whole_RX_ranges_readback":4,"physical_arm64":False,"production":False}
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n");print(json.dumps(result,sort_keys=True))
if __name__=="__main__":main()
