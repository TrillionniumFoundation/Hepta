"""Actual ARM64 guest HIA packet->lowerer->container chain, exact original fixtures."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

import argparse,hashlib,json,os,platform,select,shutil,struct,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"hia_portable_compiler_aarch64_20261224"))
from resource_all_probe import host_limits,setup
from run_capped import read_ready
from codegen_custody import argument,PROFILES
sha=lambda b:hashlib.sha256(b).hexdigest()
INPUTS={"qemu":"73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943","libc":"ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac","loader":"393ca646b316f6cb31dc82dc72becff344bf6491458f98c07036fea73f1db55e","observer":"36c9e9ae891bea346fabed223a69eb59563e451106394ee09f0f571fbf5e218f","arm64_scalar_packet":"1ceb46f5c28a2f5873117684289e58e93381883de15b1efabd30a5b32abdef21","arm64_scalar_lowering":"14c59ec516c99b637389ff47159fd02954803b971a1260e4c5a7f02559dfd805","arm64_object_container":"7ce773fb37f10a564387f722839ba7419a3bdcc99fd606439661ae338088b374"}
OBSERVER_PROFILES={"historical":INPUTS["observer"],"dot-gcc14-named-objects":"0ff5e251f21334b80f6371bc9a731bbfdf55e686b1c7b6360e4e75f86566840e"}
def selected_inputs(profile):
    assert type(OBSERVER_PROFILES[profile]) is str
    return dict(INPUTS,observer=OBSERVER_PROFILES[profile])
def source_pins():
    assert sha((HERE/"observer.c").read_bytes())=="e781fccabf9bbba557dfbd23ba5cce13315cc9299b5c5d91b4182f19d0ce6011"
    assert sha((HERE.parent/"hia_linux_arm64_ndu_emulated_20261224/observer.S").read_bytes())=="46b37d2673dc22ba8fececb708d0fe45b2903bf452fd8843f44e175efc1e2d8b"
FIXTURES="49273ba51e292434c4009368411c840882077693a73c4340e43f7c7afabdac12"
MAGIC=int.from_bytes(b"HIAA64O1","little")
def main():
    a=argparse.ArgumentParser(description=__doc__)
    for k in ("qemu","sysroot","directory","output"):a.add_argument("--"+k,type=Path,required=True)
    a.add_argument("--only",help="one exact original test fixture for a bounded independent probe");a.add_argument("--refusals-only",action="store_true")
    argument(a);a.add_argument("--observer-profile",choices=tuple(OBSERVER_PROFILES),default="historical")
    n=a.parse_args();d=n.directory.resolve();prefix=n.sysroot.resolve();out=n.output.resolve();source_pins();selected=selected_inputs(n.observer_profile)
    assert not (n.only and n.refusals_only)
    source_head,source_tree,source_contract,source_count,_=PROFILES[n.source_profile]
    build=json.loads((d/"build.json").read_bytes())
    assert (build["source_commit"],build["source_tree"],build["source_contract_sha256"],build["source_members"],build["observer_sha256"])==(source_head,source_tree,source_contract,source_count,selected["observer"])
    f={k:d/(k+".so") for k in INPUTS if k.startswith("arm64_")};f.update(qemu=n.qemu.resolve(),libc=prefix/"lib/libc.so.6",loader=prefix/"lib/ld-linux-aarch64.so.1",observer=d/"observer")
    assert platform.machine()=="x86_64" and {k:sha(v.read_bytes()) for k,v in f.items()}==selected and not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30))
    avail=int(next(x.split()[1] for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))*1024;assert avail>=1<<30
    manifest=(d/"fixtures/manifest.json").read_bytes();assert sha(manifest)==FIXTURES;refs=json.loads(manifest)
    if n.only:refs=[r for r in refs if r["name"]==n.only];assert len(refs)==1
    else:assert len(refs)==11
    out.mkdir();env={k:v for k,v in os.environ.items() if not k.startswith(("QEMU_","LD_"))}
    rows=[]
    def invoke(role,data,folder,cap,workspace,fill,output_fill):
        assert 0<len(data)<=1<<20 and 0<cap<=1<<20 and 0<workspace<=1<<20
        folder.mkdir();source=folder/"input.bin";source.write_bytes(data);raw=folder/"output.bin";ws=folder/"workspace.bin"
        command=[str(f["qemu"]),"-cpu","max","-L",str(prefix),"-E","LD_LIBRARY_PATH=/lib",str(f["observer"]),str(f[role]),str(source),str(raw),str(ws),str(cap),str(workspace),str(fill),str(output_fill),str(f["libc"])]
        start=time.monotonic();job=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,preexec_fn=setup)
        used=False;host=None;line=b"";timeout=False
        try:
            line=read_ready(job,start+5)
            if line==b"ORIGINAL_RESOURCE_GATES_READY\n":
                host=host_limits(job.pid);used=all(v["exact"] for v in host.values())
            o,e=job.communicate(input=b"Y" if used else b"",timeout=max(0.1,20-(time.monotonic()-start)))
        except (subprocess.TimeoutExpired,OSError,StopIteration):
            timeout=True;job.kill();o,e=job.communicate(timeout=5)
        (folder/"guest.stdout").write_bytes(line+o);(folder/"guest.stderr").write_bytes(e)
        report={"role":role,"actual_exit":job.returncode,"actual_guest_ready":line==b"ORIGINAL_RESOURCE_GATES_READY\n","actual_host_caps":host,"f0_handshake":used,"timed_out":timeout,"source_sha256":sha(data),"source_bytes":len(data),"output_capacity":cap,"workspace_bytes":workspace,"workspace_fill":fill,"output_fill":output_fill,"actual_stdout_sha256":sha(line+o),"actual_stderr_sha256":sha(e),"actual_stderr":e.decode(errors="replace")[-300:],"actual_compiler_helper_DSO_sha256":selected[role],"exact_inputs":selected,"observer_profile":n.observer_profile,"source_profile":n.source_profile}
        if job.returncode!=0 or not used or not raw.exists() or not ws.exists():
            (folder/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");raise RuntimeError("actual original gate/helper failed "+role+" "+str(report))
        actual=json.loads(o);b=raw.read_bytes();w=ws.read_bytes()
        assert not e and len(b)==cap and len(w)==workspace and source.read_bytes()==data and actual["abi_status"]==0 and actual["actual_abi_guards"] and actual["x18_unchanged"] and actual["source_unchanged"] and actual["loaded_hia_glibc_before_after"] and actual["actual_original_numeric_process_bounds"]
        assert {k:sha(v.read_bytes()) for k,v in f.items()}==selected
        report.update(actual_result=actual,actual_output_sha256=sha(b),actual_workspace_sha256=sha(w));(folder/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");return b,w,report
    if n.refusals_only:
        raw=(d/"refusals/manifest.json").read_bytes();assert sha(raw)=="b07c7c2df6742551a0479246dd889cf8dc84bacebec8db0b040bcd1bfd974c3d"
        for r in json.loads(raw):
            data=(d/"refusals"/(r["name"]+".bin")).read_bytes();assert sha(data)==r["input_sha256"]
            b,w,rep=invoke(r["role"],data,out/r["name"],r["output_capacity"],r["workspace_bytes"],r["workspace_fill"],r["output_fill"])
            assert rep["actual_result"]["core_u32"]==r["expected_status"]
            unchanged=(b==bytes([r["output_fill"]])*r["output_capacity"] and w==bytes([r["workspace_fill"]])*r["workspace_bytes"])
            if r["original_contract_no_write"]:assert unchanged
            rows.append({"name":r["name"],"actual_status":rep["actual_result"]["core_u32"],"exact_original_refusal":True,"actual_output_workspace_unchanged":unchanged,"original_no_write_required":r["original_contract_no_write"],"actual_output_sha256":sha(b),"actual_workspace_sha256":sha(w)})
        report={"actual_original_refusal_rows":rows,"actual_calls":len(rows),"actual_original_all_host_guest_caps":True,"target_code_executed":False,"production":False}
        (out/"summary.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,sort_keys=True));return
    for row in refs:
        name=row["name"];ref=d/"fixtures"/name;target=out/name;target.mkdir()
        vals={k:(ref/k).read_bytes() for k in row["files"]};assert all({"bytes":len(v),"sha256":sha(v)}==row["files"][k] for k,v in vals.items())
        # Actual guest packet helper output, not the retained reference packet,
        # is the only lowering input after exact independent comparison.
        b,w,p=invoke("arm64_scalar_packet",vals["original.core"],target/"packet",row["packet_capacity"],row["packet_workspace"],0,0)
        length=p["actual_result"]["core_u32"];actual_packet=b[:length];assert length==len(vals["reference.packet"]) and actual_packet==vals["reference.packet"]
        b,w,l=invoke("arm64_scalar_lowering",actual_packet,target/"lowering",2480,8,0x5a,0xa5)
        expected=struct.pack("<2Q",len(vals["reference.text"]),row["frame"])+vals["reference.text"];assert l["actual_result"]["core_u32"]==0 and b==expected+b"\xa5"*(2480-len(expected)) and w==struct.pack("<Q",len(expected))
        actual_text=b[16:16+len(vals["reference.text"])];object_rows=[]
        for form,command,refname in (("android",1,"reference.android.o"),("macos",2,"reference.macos.o")):
            symbol=name.encode("ascii");packet=struct.pack("<8Q",MAGIC,command,len(symbol),len(actual_text),0,0,0,0)+symbol+actual_text
            b,w,r=invoke("arm64_object_container",packet,target/form,4104,8,0x5a,0xa5)
            original=vals[refname];wanted=struct.pack("<Q",len(original))+original
            assert r["actual_result"]["core_u32"]==0 and b==wanted+b"\xa5"*(4104-len(wanted)) and w==struct.pack("<Q",len(wanted))
            actual_object=b[8:8+len(original)];assert actual_object==original
            (target/(form+"-actual.o")).write_bytes(actual_object)
            object_rows.append({"target":form,"actual_object_bytes":len(actual_object),"actual_object_sha256":sha(actual_object),"exact_retained_reference":True})
        rows.append({"name":name,"actual_packet_bytes":len(actual_packet),"actual_packet_sha256":sha(actual_packet),"actual_lowering_text_bytes":len(actual_text),"actual_lowering_text_sha256":sha(actual_text),"actual_frame":row["frame"],"actual_objects":object_rows,"actual_guest_helper_calls":4,"all_original_host_guest_limits":True,"actual_abi_guard_file_RX_checks":True})
        print(json.dumps(rows[-1],sort_keys=True),flush=True)
    report={"source_head":source_head,"source_profile":n.source_profile,"observer_profile":n.observer_profile,"exact_inputs":selected,"original_reference_manifest_sha256":FIXTURES,"actual_rows":rows,"actual_packet_guest_calls":len(rows),"actual_lowering_guest_calls":len(rows),"actual_container_guest_calls":2*len(rows),"actual_target_ELF_objects_produced":len(rows),"actual_target_MachO_objects_produced":len(rows),"actual_f0_calls":4*len(rows),"actual_target_output_code_executed":False,"actual_physical_arm64":False,"whole_arm64_selfhost":False,"production":False}
    (out/"summary.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps({k:v for k,v in report.items() if k!="actual_rows"},sort_keys=True))
if __name__=="__main__":main()
