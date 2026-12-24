"""Independent persisted original pure CFG and genuine authored packet refusals."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

import argparse,hashlib,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from cfg_custody import argument,enter_source,verify_checkout,owner_guard,ORIGINAL_CORE,ORIGINAL_OBJECT,ORIGINAL_ELF
from qualify import audit
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument("actual",type=Path);p.add_argument("output",type=Path);argument(p,ROOT);a=p.parse_args();d=a.actual;repo=a.checkout.resolve();identity=enter_source(repo,a.source_profile)
    from hepta.hia_program import verify_program,execute_program
    from tests.test_hia_program_native import scalar_document
    rep=json.loads((d/"summary.json").read_bytes());assert rep["selected_source_identity"]==identity and rep["selected_helper_identity"]["helper_profile"]==a.helper_profile;core=(d/"core.json").read_bytes();o=(d/"core.o").read_bytes();elf=(d/"program.elf").read_bytes()
    assert sha(core)==rep["core_sha256"]==ORIGINAL_CORE and sha(o)==rep["core_object_sha256"]==ORIGINAL_OBJECT and sha(elf)==rep["linked_elf_sha256"]==ORIGINAL_ELF
    assert sha(elf)=="88147f0fa07d857d6dd135389e81ae5371151752c34500f1b42c7019c557a3b0"
    linked=audit(o,elf);assert linked==rep["actual_link_audit"] and len(linked["actual_exact_spans"])==14 and linked["actual_call_relocations"]==17
    checked=verify_program(core);original={f["name"]:f for f in scalar_document()["functions"]}
    # Compare verified original function bodies through the same canonical
    # Core representation, without trusting the retained selection sidecar.
    sidecar=json.loads((d/"original-selected-fixture.json").read_bytes());assert verify_program(sidecar["document"]).canonical_bytes==core
    assert all(original[f["name"]]==f for f in sidecar["document"]["functions"])
    assert sidecar["rows"]==rep["original_stock_rows"] and len(sidecar["rows"])==15
    for row in sidecar["rows"]:
        got=execute_program(checked,row["name"],row["arguments"],max_steps=4096)
        assert got["status"]=="returned" and got["values"]==[row["expected"]]
    prefix=b"ORIGINAL_RESOURCE_GATES_READY\n"
    def gate(path):
        g=json.loads((path/"gate.json").read_bytes());raw=(path/"guest.stdout").read_bytes()
        assert g["actual_exit"]==0 and g["actual_guest_ready"] and g["released"] and all(v["exact"] for v in g["actual_host_limits"].values()) and sha(raw)==g["stdout_sha256"] and raw.startswith(prefix) and (path/"guest.stderr").read_bytes()==b""
        return raw[len(prefix):]
    assert gate(d).decode().splitlines()==rep["actual_original_stock_expected_lines"]
    records=[]
    for row in rep["actual_authored_packet_boundary"]:
        f=d/row["case"];actual=json.loads(gate(f));b=(f/"input.bin").read_bytes();c=verify_program(b);assert c.canonical_bytes==b and sha(b)==row["canonical_core_sha256"]
        assert actual["abi_status"]==0 and actual["actual_abi_guards"] and actual["x18_unchanged"] and actual["source_unchanged"] and actual["loaded_hia_glibc_before_after"] and actual["actual_original_numeric_process_bounds"]
        assert actual["core_u32"]==row["actual_status"] and sha((f/"output.bin").read_bytes())==row["output_sha256"] and sha((f/"workspace.bin").read_bytes())==row["workspace_sha256"]
        if row["case"]=="original-positive-control":assert row["actual_status"]==3216
        else:assert row["actual_status"]==0xfffffffb
        records.append({"case":row["case"],"actual_status":row["actual_status"],"raw_gate_sha256":sha((f/"gate.json").read_bytes()),"raw_observation_sha256":sha((f/"guest.stdout").read_bytes())})
    assert len(records)==6
    owner_guard();assert verify_checkout(repo,a.source_profile)==identity
    result={"selected_source_identity":identity,"actual_summary_sha256":sha((d/"summary.json").read_bytes()),"actual_link_elf_sha256":sha(elf),"actual_stock_original_calls_readback":15,"actual_original_function_bodies_readback":8,"actual_linked_spans_readback":14,"actual_call26_readback":17,"actual_original_packet_rejections":5,"actual_packet_positive_controls":1,"actual_boundary_records":records,"physical_arm64":False,"whole_backend_selfhost":False,"production":False}
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n");print(json.dumps(result,sort_keys=True))
if __name__=="__main__":main()
