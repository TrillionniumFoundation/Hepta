"""Independent actual capped ARM64 finite helper raw packet/text/object readback."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

import argparse,hashlib,json,struct,sys
from pathlib import Path
from run_chain import INPUTS,FIXTURES,MAGIC,OBSERVER_PROFILES,selected_inputs,source_pins
from codegen_custody import argument,enter_source,verify_checkout,owner_guard
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("directory",type=Path);a.add_argument("checkout",type=Path)
    argument(a);a.add_argument("--observer-profile",choices=tuple(OBSERVER_PROFILES),default="historical")
    n=a.parse_args();d=n.directory;repo=n.checkout.resolve();identity=enter_source(repo,n.source_profile);source_pins();selected=selected_inputs(n.observer_profile)
    from hepta.object_symbols import inspect_object_symbols
    assert sha((d/"observer").read_bytes())==selected["observer"]
    assert all(sha((d/(role+".so")).read_bytes())==digest for role,digest in selected.items() if role.startswith("arm64_"))
    mf=(d/"fixtures/manifest.json").read_bytes();assert sha(mf)==FIXTURES;refs=json.loads(mf);assert len(refs)==11
    def actual(root,expected_input,role):
        report=json.loads((root/"report.json").read_bytes());src=(root/"input.bin").read_bytes();out=(root/"output.bin").read_bytes();ws=(root/"workspace.bin").read_bytes();so=(root/"guest.stdout").read_bytes();se=(root/"guest.stderr").read_bytes()
        assert src==expected_input and sha(src)==report["source_sha256"] and report["role"]==role and report["actual_compiler_helper_DSO_sha256"]==selected[role]
        if n.observer_profile!="historical":assert report["exact_inputs"]==selected and report["observer_profile"]==n.observer_profile and report["source_profile"]==n.source_profile
        assert report["actual_exit"]==0 and report["actual_guest_ready"] and report["f0_handshake"] and all(v["exact"] for v in report["actual_host_caps"].values()) and not report["timed_out"] and not se
        assert so.splitlines()[0]==b"ORIGINAL_RESOURCE_GATES_READY" and json.loads(so.splitlines()[1])==report["actual_result"]
        r=report["actual_result"];assert r["abi_status"]==0 and all(r[x] for x in ("source_unchanged","actual_abi_guards","x18_unchanged","loaded_hia_glibc_before_after","actual_original_numeric_process_bounds"))
        assert len(out)==report["output_capacity"] and len(ws)==report["workspace_bytes"] and (sha(out),sha(ws),sha(so),sha(se))==(report["actual_output_sha256"],report["actual_workspace_sha256"],report["actual_stdout_sha256"],report["actual_stderr_sha256"])
        return out,ws,r["core_u32"]
    results=[];count=0
    for row in refs:
        name=row["name"];ref=d/"fixtures"/name;work=d/"all-original-fixtures"/name
        v={k:(ref/k).read_bytes() for k in row["files"]};assert all({"sha256":sha(b),"bytes":len(b)}==row["files"][k] for k,b in v.items())
        b,w,status=actual(work/"packet",v["original.core"],"arm64_scalar_packet");assert status==len(v["reference.packet"]);packet=b[:status];assert packet==v["reference.packet"]
        b,w,status=actual(work/"lowering",packet,"arm64_scalar_lowering");assert status==0
        length,frame=struct.unpack_from("<2Q",b);text=b[16:16+length];assert frame==row["frame"] and text==v["reference.text"] and w==struct.pack("<Q",16+length) and b[16+length:]==b"\xa5"*(2480-16-length)
        objects=[]
        for tag,cmd in (("android",1),("macos",2)):
            sym=name.encode();inp=struct.pack("<8Q",MAGIC,cmd,len(sym),len(text),0,0,0,0)+sym+text
            b,w,status=actual(work/tag,inp,"arm64_object_container");assert status==0
            size,=struct.unpack_from("<Q",b);object=b[8:8+size];assert object==v["reference."+tag+".o"]==(work/(tag+"-actual.o")).read_bytes() and w==struct.pack("<Q",8+size) and b[8+size:]==b"\xa5"*(4104-8-size)
            symbols=inspect_object_symbols(object,"ELF64" if tag=="android" else "MACHO64",183 if tag=="android" else 0x0100000c);assert symbols["defined"]==frozenset({name}) and not symbols["undefined"]
            objects.append({"target":tag,"actual_bytes":len(object),"actual_sha256":sha(object),"exact_symbol":name,"no_undefined_symbols":True})
        results.append({"fixture":name,"actual_packet_sha256":sha(packet),"actual_text_sha256":sha(text),"actual_frame":frame,"actual_objects":objects});count+=4
    # Independently reread all four first-fixture repeat inputs/outputs, not
    # just their object result seals. Packet scratch retains original semantics.
    first=refs[0];name=first["name"];ref=d/"fixtures"/name;repeat=d/"first-fixture"/name
    v={k:(ref/k).read_bytes() for k in first["files"]}
    b,w,status=actual(repeat/"packet",v["original.core"],"arm64_scalar_packet");assert status==len(v["reference.packet"]) and b[:status]==v["reference.packet"];packet=b[:status]
    b,w,status=actual(repeat/"lowering",packet,"arm64_scalar_lowering");assert status==0
    length,frame=struct.unpack_from("<2Q",b);text=b[16:16+length]
    assert frame==first["frame"] and text==v["reference.text"] and w==struct.pack("<Q",16+length) and b[16+length:]==b"\xa5"*(2480-16-length)
    for tag,cmd in (("android",1),("macos",2)):
        sym=name.encode();inp=struct.pack("<8Q",MAGIC,cmd,len(sym),len(text),0,0,0,0)+sym+text
        b,w,status=actual(repeat/tag,inp,"arm64_object_container");assert status==0
        size,=struct.unpack_from("<Q",b);obj=b[8:8+size]
        assert obj==v["reference."+tag+".o"]==(repeat/(tag+"-actual.o")).read_bytes()==(d/"all-original-fixtures"/name/(tag+"-actual.o")).read_bytes()
        assert w==struct.pack("<Q",8+size) and b[8+size:]==b"\xa5"*(4104-8-size)
    neg=json.loads((d/"refusals/manifest.json").read_bytes());negative=[]
    for r in neg:
        src=(d/"refusals"/(r["name"]+".bin")).read_bytes();assert sha(src)==r["input_sha256"]
        b,w,status=actual(d/"actual-refusals"/r["name"],src,r["role"]);assert status==r["expected_status"]
        unchanged=b==bytes([r["output_fill"]])*r["output_capacity"] and w==bytes([r["workspace_fill"]])*r["workspace_bytes"]
        if r["original_contract_no_write"]:assert unchanged
        negative.append({"name":r["name"],"actual_status":status,"output_workspace_unchanged":unchanged,"original_no_write_required":r["original_contract_no_write"]})
    owner_guard();assert verify_checkout(repo,n.source_profile)==identity
    print(json.dumps({"actual_repeat_guest_calls_independently_reread":4,"selected_source_identity":identity,"observer_profile":n.observer_profile,"actual_main_guest_calls_independently_reread":count,"actual_fixture_count":len(results),"actual_ELF_objects":11,"actual_MachO_objects":11,"all_exact_original_references":True,"all_actual_packet_to_lowerer_to_container_input_joins":True,"actual_original_refusal_calls_independently_reread":len(negative),"actual_refusals":negative,"separate_first_case_repeat_objects_exact":True,"actual_rows":results,"readback_no_target_execution":True,"native_arm64_selfhost":False,"production":False},sort_keys=True))
if __name__=="__main__":main()
