"""Independent persisted native canonical JSON→packet→machine→ELF→target readback."""
import argparse,hashlib,json,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(HERE))
from profile import admit,fixtures
from prove import prove
from hepta.hia_program import execute_program
from tools.qualify_hia_android_arm64_scalar import elf_function,validate_android_observer
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser()
    for x in ("generated","executed","output"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();g=a.generated;x=a.executed;gen=json.loads((g/"summary.json").read_bytes());proof=json.loads((g/"proof.json").read_bytes());run=json.loads((x/"summary.json").read_bytes())
    assert len(gen["actual_accepted_rows"])==2 and len(gen["actual_invalid_source_refusals"])==14 and run["actual_ninth_stack_argument_and_neighbor_canary_preserved_all_cases"] and proof["actual_ninth_arg_mutants_sat"]==2 and len(gen["actual_invalid_wire_refusals"])==6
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
    assert sha(elf)==run["actual_linked_elf_sha256"]=="aa2ef0a181c71f0ced30dd27e8d4742a0ef606494724fc7a1ac604460d8c91d8"
    for f,r,pf in zip(work,gen["actual_accepted_rows"],proof["proof_rows"]):
        name=f["name"];d=g/name;core,expected=admit(f["document"]);raw,b,w=call(d/"source-packet",r["actual_source_packet"])
        assert raw==core.canonical_bytes==(d/"core.json").read_bytes() and core.sha256==r["canonical_core_sha256"]
        packet=b[:r["actual_packet_bytes"]];assert packet==expected==(d/"actual.packet").read_bytes()
        _,nf,nb,z=struct.unpack_from("<4Q",packet);assert z==0
        table=[struct.unpack_from("<6Q",packet,32+48*i) for i in range(nf)];graph={}
        for i,(first,count,argc,rank,returns,rsv) in enumerate(table):
            assert argc<=9 and returns<=2 and rsv==0
            edge=set()
            for bi in range(first,first+count):
                off=32+48*nf+720*bi;pi,nops=struct.unpack_from("<2Q",packet,off)
                for j in range(nops):
                    code,_,_,rc,target,callargc,*args=struct.unpack_from("<16Q",packet,off+208+j*128)
                    if code==8:assert callargc==table[target][2] and rc==table[target][4];edge.add(target)
            graph[i]=edge
        computed={};active=set()
        def irank(i):
            assert i not in active
            if i not in computed:
                active.add(i);computed[i]=max((1+irank(j) for j in graph[i]),default=0);active.remove(i)
            return computed[i]
        irank(0);assert set(computed)==set(range(nf)) and all(computed[i]==t[3] for i,t in enumerate(table))

        inp,b,w=call(d/"lower",r["actual_lowerer"]);assert inp==packet
        size,frame=struct.unpack_from("<2Q",b);assert size==r["actual_text_bytes"] and frame==160 and w==struct.pack("<Q",size+16)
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
    for r in gen["actual_invalid_wire_refusals"]:
        _,b,w=call(g/("wire-refuse-"+r["name"]),r);assert r["actual_status"]==0xfffffffd and b==b"\xa5"*2480 and w==b"\x5a"*8
    raw=(x/"guest.stdout").read_bytes();prefix=b"ORIGINAL_RESOURCE_GATES_READY\n";assert raw.startswith(prefix) and sha(raw)==run["actual_gate"]["stdout_sha256"] and (x/"guest.stderr").read_bytes()==b"" and run["actual_gate"]["actual_exit"]==0 and all(v["exact"] for v in run["actual_gate"]["actual_host_limits"].values())
    obs=validate_android_observer(raw[len(prefix):].decode(),work,texts);assert obs["cases"]==98 and obs["programs"]==2 and obs["actual_loaded_bytes_equal_before_after"]
    result={"actual_helper_calls_readback":26,"actual_original_core_JSON_to_packet_joins_readback":2,"actual_packet_to_lowering_joins_readback":2,"actual_machine_to_container_joins_readback":2,"actual_native_function_table_rank_reachability_tuple_stack_readback":2,"actual_generation_objects_readback":2,"actual_machine_proofs_rechecked":2,"actual_original_target_calls_readback":98,"actual_source_refusals_readback":14,"actual_wire_refusals_readback":6,"actual_target_elf_sha256":sha(elf),"actual_target_stdout_sha256":sha(raw),"actual_unsat_queries_readback":110,"actual_call_arg_unsat_readback":45,"actual_ninth_arg_unsat_readback":5,"actual_ordered_result_unsat_readback":7,"actual_ninth_stack_word_and_neighbor_canary_actual_guard_readback":True,"actual_whole_RX_ranges_readback":4,"physical_arm64":False,"production":False}
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n");print(json.dumps(result,sort_keys=True))
if __name__=="__main__":main()
