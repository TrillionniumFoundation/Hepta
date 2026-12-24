"""Independent persisted exact HIA→machine→object→loaded execution custody."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

import argparse,hashlib,json,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from pure_custody import argument,enter_source,verify_checkout,owner_guard
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser()
    for x in ("generated","executed","output"):p.add_argument("--"+x,type=Path,required=True)
    argument(p,ROOT);a=p.parse_args();repo=a.checkout.resolve();identity=enter_source(repo,a.source_profile)
    from profile import admit,fixtures
    from prove import prove
    from hepta.hia_program import execute_program
    from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
    from tools.qualify_hia_android_arm64_scalar import elf_function,validate_android_observer
    g=a.generated;x=a.executed;gen=json.loads((g/"summary.json").read_bytes());proof=json.loads((g/"proof.json").read_bytes());run=json.loads((x/"summary.json").read_bytes());assert len(gen["actual_accepted_rows"])==2 and len(gen["actual_invalid_packet_refusals"])==13
    assert gen["selected_source_identity"]==run["selected_source_identity"]==identity
    assert sha((g/"summary.json").read_bytes())==run["source_generation_summary_sha256"] and sha((g/"proof.json").read_bytes())==run["source_proof_sha256"]
    def call(d,identity):
        raw=(d/"guest.stdout").read_bytes();prefix=b"ORIGINAL_RESOURCE_GATES_READY\n";assert raw.startswith(prefix)
        r=json.loads(raw[len(prefix):]);gate=json.loads((d/"gate.json").read_bytes());assert sha(raw)==identity["actual_stdout_sha256"]==gate["stdout_sha256"] and gate["actual_exit"]==0 and gate["released"] and gate["actual_guest_ready"] and all(k["exact"] for k in gate["actual_host_limits"].values()) and (d/"guest.stderr").read_bytes()==b""
        assert r["core_u32"]==identity["actual_status"] and r["abi_status"]==0 and r["actual_abi_guards"] and r["x18_unchanged"] and r["source_unchanged"] and r["loaded_hia_glibc_before_after"] and r["actual_original_numeric_process_bounds"]
        inp=(d/"input.bin").read_bytes();out=(d/"output.bin").read_bytes();ws=(d/"workspace.bin").read_bytes()
        assert sha(inp)==identity["input_sha256"] and sha(out)==identity["actual_output_sha256"] and sha(ws)==identity["actual_workspace_sha256"]
        return inp,out,ws
    texts=[];work=fixtures();elf=(x/"observer.elf").read_bytes()
    assert sha(elf)==run["actual_linked_elf_sha256"]=="ad72b10fd0246c6c5a234e9e7e8497cebe557ee770bb3b13e8c9db9cfe4b2646"
    for f,r,pf in zip(work,gen["actual_accepted_rows"],proof["actual_proven_objects"]):
        name=f["name"];d=g/name;core,packet=admit(f["document"]);assert core.sha256==r["canonical_core_sha256"] and core.canonical_bytes==(d/"core.json").read_bytes()
        raw,b,w=call(d/"lower",r["actual_lowerer"]);assert raw==packet==(d/"wire.bin").read_bytes()
        size,frame=struct.unpack_from("<2Q",b);assert size==1056 and frame==64 and w==struct.pack("<Q",size+16)
        t=b[16:16+size];assert t==(d/"actual.text").read_bytes() and b[16+size:]==b"\xa5"*(2480-16-size)
        assert Elf((d/"reference.o").read_bytes(),1).body(name)==t and {"name":name,**prove(f["document"],t)}==pf
        raw,b,w=call(d/"container",r["actual_container"]);assert raw[64+len(name):]==t
        extent=struct.unpack_from("<Q",b)[0];obj=b[8:8+extent];assert extent==1744 and w==struct.pack("<Q",extent+8) and b[8+extent:]==b"\xa5"*(4104-8-extent)
        assert obj==(d/"actual.o").read_bytes()==(x/(name+".o")).read_bytes()==(HERE/"evidence/actual-generated"/(name+".o")).read_bytes() and sha(obj)==r["actual_object_sha256"]
        assert elf_function(obj,name,len(t))==elf_function(elf,name,len(t),executable=True)==t
        texts.append(t)
        for case in f["cases"]:
            answer=execute_program(core,name,case["arguments"],max_steps=4096);assert answer["status"]=="returned" and answer["values"]==[case["expected"]]
    for r in gen["actual_invalid_packet_refusals"]:
        _,b,w=call(g/("refuse-"+r["name"]),r);assert r["actual_status"]==0xfffffffd and b==b"\xa5"*2480 and w==b"\x5a"*8
    raw=(x/"guest.stdout").read_bytes();prefix=b"ORIGINAL_RESOURCE_GATES_READY\n";assert raw.startswith(prefix) and sha(raw)==run["actual_gate"]["stdout_sha256"] and (x/"guest.stderr").read_bytes()==b"" and run["actual_gate"]["actual_exit"]==0 and all(v["exact"] for v in run["actual_gate"]["actual_host_limits"].values())
    obs=validate_android_observer(raw[len(prefix):].decode(),work,texts);assert obs["cases"]==180 and obs["programs"]==2 and obs["actual_loaded_bytes_equal_before_after"]
    owner_guard();assert verify_checkout(repo,a.source_profile)==identity
    result={"selected_source_identity":identity,"actual_helper_calls_readback":17,"actual_generation_objects_readback":2,"actual_refusals_unchanged_readback":13,"actual_machine_proofs_rechecked":2,"actual_unsat_queries_readback":29,"actual_original_target_calls_readback":180,"actual_whole_RX_ranges_readback":4,"actual_target_stdout_sha256":sha(raw),"actual_target_elf_sha256":sha(elf),"actual_generation_summary_sha256":sha((g/"summary.json").read_bytes()),"actual_proof_summary_sha256":sha((g/"proof.json").read_bytes()),"actual_execution_summary_sha256":sha((x/"summary.json").read_bytes()),"physical_arm64":False,"production":False}
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n");print(json.dumps(result,sort_keys=True))
if __name__=="__main__":main()
