"""Linux AArch64 QEMU: exact guest-produced ELF objects, unchanged stock observer."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

import argparse,hashlib,json,os,platform,select,shutil,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
from execution_custody import argument,enter_source,verify_checkout,owner_guard,admitted_objects,SUPPORT,ORIGINAL_ELF,ORIGINAL_STDOUT,HISTORICAL
from resource_all_probe import host_limits,setup
from run_capped import read_ready
sha=lambda b:hashlib.sha256(b).hexdigest()
HEAD="3cf54a79c8befd4ca574367153e5d934e3603d94"
TREE="17c207440a0d6f11e460687667e732d1ff37fc4a"
EVIDENCE=HERE.parent/"hia_arm64_host_scalar_codegen_20261224/evidence"
TOOLS={"aarch64-linux-gnu-ld":"bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a","aarch64-linux-gnu-gcc-14":"fb743ca27a77466c91da66047eec879a615993feaabd860aaf3750e7b222b131","qemu-aarch64":"73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943"}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tool-root",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    argument(p,ROOT)
    a=p.parse_args();root=a.tool_root.resolve();out=a.output.resolve();repo=a.checkout.resolve()
    identity=enter_source(repo,a.source_profile)
    from tools.qualify_hia_macos_arm64_scalar import fixtures,fixture_files,_fixture_include
    from tools.qualify_hia_android_arm64_scalar import elf_function,validate_android_observer
    from hepta.hia_program import verify_program,execute_program
    assert platform.machine()=="x86_64" and not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30))
    avail=int(next(x.split()[1] for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))*1024;assert avail>=1<<30
    refs,objects,bindings=admitted_objects(repo,a.source_profile,a.generated_root)
    assert sha((HERE/"resource_gate.c").read_bytes())=="af74436a8f572939d9e047ef78ff103ca6de6f268e72586b9f9f0cb6983bffec"
    tool={k:root/"usr/bin"/k for k in TOOLS}
    assert all(sha(tool[k].read_bytes())==v for k,v in TOOLS.items())
    out.mkdir()
    workload=fixtures();texts=[];identities=[]
    for f in workload:
        name=f["name"];r=refs[name];raw=objects[name]
        checked=verify_program(fixture_files()[name+".core.json"]);data=checked.canonical_bytes
        assert sha(data)==r["core_sha256"]
        for case in f["cases"]:
            result=execute_program(checked,name,case["arguments"],max_steps=128)
            assert result["status"]=="returned" and result["values"]==[case["expected"]]
        text=elf_function(raw,name,r["files"]["reference.text"]["bytes"])
        assert sha(text)==r["files"]["reference.text"]["sha256"]
        assert r["files"]["reference.android.o"]=={"bytes":len(raw),"sha256":sha(raw)}
        (out/(name+".o")).write_bytes(raw)
        texts.append(text);identities.append({"symbol":name,"actual_guest_object_sha256":sha(raw),"bytes":len(raw),"text_sha256":sha(text),"text_bytes":len(text),"core_sha256":sha(data)})
    assert len(identities)==11 and sum(len(f["cases"]) for f in workload)==868
    (out/"fixture.inc").write_text(_fixture_include(workload,texts))
    support=("android_arm64_scalar_observer.c","android_arm64_scalar_observer.S","android_arm64_scalar_link.ld","hia_linux_proc_maps.h","hia_linux_proc_maps_controls.c")
    for name in support:
        raw=(repo/"tools"/name).read_bytes();assert sha(raw)==SUPPORT[name];(out/name).write_bytes(raw)
    env=dict(os.environ,LD_LIBRARY_PATH=str(root/"usr/lib/x86_64-linux-gnu"));cross=root/"usr/aarch64-linux-gnu";base=[str(tool["aarch64-linux-gnu-gcc-14"]),"--sysroot="+str(root),"-B",str(cross/"bin")+"/","-B",str(root/"usr/lib/gcc-cross/aarch64-linux-gnu/14")+"/"]
    def run(label,cmd,timeout=35):
        z=subprocess.run(cmd,cwd=out,capture_output=True,env=env,timeout=timeout)
        (out/(label+".stdout")).write_bytes(z.stdout);(out/(label+".stderr")).write_bytes(z.stderr)
        assert z.returncode==0, (label,z.returncode,z.stderr.decode(errors="replace"))
        return z.stdout
    cc=shutil.which("cc");assert cc
    run("mapping-compile",[cc,"-std=c11","-O2","-Wall","-Wextra","-Werror","hia_linux_proc_maps_controls.c","-o","mapping-parser-controls"])
    assert run("mapping-controls",[str(out/"mapping-parser-controls")],5)==b"HIA_PROC_MAPS_CONTROLS_PASS 24\n"
    flags=["-ffixed-x18","-mgeneral-regs-only","-ffreestanding","-nostdinc","-fno-builtin","-fno-stack-protector","-fno-pie","-fno-asynchronous-unwind-tables","-fno-unwind-tables","-O2","-Wall","-Wextra","-Werror","-std=c11"]
    run("compile-stock-c",base+flags+["-Dobserver_main=stock_observer_main","-c","android_arm64_scalar_observer.c","-o","stock-c.o"])
    # GNU gas spells the same end-of-macro directive .endm; preserve and
    # bind the original LLVM source and change exactly that single token.
    assembly=(out/"android_arm64_scalar_observer.S").read_bytes()
    assert assembly.count(b"\n.endmacro\n")==1
    adapted=assembly.replace(b"\n.endmacro\n",b"\n.endm\n")
    (out/"gnu-stock.S").write_bytes(adapted)
    run("compile-stock-asm",base+["-c","gnu-stock.S","-o","stock-s.o"])
    run("compile-gate",base+flags+["-c",str(HERE/"resource_gate.c"),"-o","resource-gate.o"])
    elf=out/"observer.elf"
    run("link",[str(tool["aarch64-linux-gnu-ld"]),"-m","aarch64linux","-static","-z","noexecstack","-z","max-page-size=65536","-T","android_arm64_scalar_link.ld","stock-c.o","stock-s.o","resource-gate.o",*[f["name"]+".o" for f in workload],"-o",str(elf)],45)
    image=elf.read_bytes();assert len(image)==69672 and sha(image)==ORIGINAL_ELF
    assert all(elf_function(image,f["name"],len(t),executable=True)==t for f,t in zip(workload,texts))
    owner_guard();assert verify_checkout(repo,a.source_profile)==identity
    assert all(sha(tool[k].read_bytes())==v for k,v in TOOLS.items())
    env={k:v for k,v in os.environ.items() if not k.startswith(("QEMU_","LD_"))}
    start=time.monotonic();proc=subprocess.Popen([str(tool["qemu-aarch64"]),"-cpu","max",str(elf)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,preexec_fn=setup);host=None;ready=b"";released=False
    try:
        ready=read_ready(proc,start+5)
        if ready==b"ORIGINAL_RESOURCE_GATES_READY\n":
            host=host_limits(proc.pid);released=all(v["exact"] for v in host.values())
        o,e=proc.communicate(input=b"Y" if released else b"",timeout=max(0.1,20-(time.monotonic()-start)))
    except (subprocess.TimeoutExpired,OSError,StopIteration):
        proc.kill();o,e=proc.communicate(timeout=5)
    (out/"guest.stdout").write_bytes(ready+o);(out/"guest.stderr").write_bytes(e)
    report={"source_remote_head":identity["source_head"],"source_tree":identity["source_tree"],"selected_source_identity":identity,"actual_generation_bindings":bindings,"actual_objects":identities,"actual_linked_elf_sha256":sha(image),"actual_linked_elf_bytes":len(image),"stock_support_sha256":{n:sha((out/n).read_bytes()) for n in support},"resource_gate_sha256":sha((HERE/"resource_gate.c").read_bytes()),"stock_gnu_assembly_adapter_sha256":sha(adapted),"only_assembly_dialect_change":".endmacro -> .endm","actual_tools":TOOLS,"mapping_parser_controls":24,"actual_guest_ready":ready==b"ORIGINAL_RESOURCE_GATES_READY\n","actual_host_caps":host,"target_call_release":released,"actual_exit":proc.returncode,"actual_stdout_sha256":sha(ready+o),"actual_stderr_sha256":sha(e),"actual_execution_host":"Linux AArch64 QEMU user-mode","physical_arm64":False,"android_or_macos_execution":False,"production":False}
    (out/"summary.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    assert proc.returncode==0 and released and not e
    if a.source_profile==HISTORICAL:assert sha(ready+o)==ORIGINAL_STDOUT
    # Absolute SP values are process-local. The current profile preserves
    # exact new raw bytes and requires the unchanged complete stock ABI
    # validator; historical profile continues to require its exact raw hash.
    observation=validate_android_observer(o.decode(),workload,texts)
    # Existing observer's historical field name describes its original Android
    # qualification. Here it is the same Linux integer ABI observer on QEMU.
    assert observation.pop("android_integer_abi_observed")
    observation["linux_aarch64_integer_abi_observed"]=True
    assert elf.read_bytes()==image and all(sha((out/(f["symbol"]+".o")).read_bytes())==f["actual_guest_object_sha256"] for f in identities)
    owner_guard();assert verify_checkout(repo,a.source_profile)==identity
    _,reread,after=admitted_objects(repo,a.source_profile,a.generated_root);assert reread==objects and after==bindings
    assert all(sha(tool[k].read_bytes())==v for k,v in TOOLS.items())
    report.update(historical_raw_stdout_sha256=ORIGINAL_STDOUT,historical_raw_stdout_byte_identity=sha(ready+o)==ORIGINAL_STDOUT,current_profile_process_local_sp_checked=True,actual_observation=observation,actual_original_core_oracle_cases=868,actual_guest_objects_used_without_reemitting=True,actual_original_all_guest_host_limits=True,actual_target_object_link_loaded_text_equal=True)
    (out/"summary.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps({k:v for k,v in report.items() if k!="actual_objects"},sort_keys=True))
if __name__=="__main__":main()
