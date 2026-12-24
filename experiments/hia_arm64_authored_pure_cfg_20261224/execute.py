"""Actual native-generated two CFG objects, exact independent observer and original caps."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

import argparse,hashlib,json,os,platform,shutil,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(HERE.parent/"hia_aarch64_stock_pure_cfg_20261224"))
from qualify import caprun
from pure_custody import argument,enter_source,verify_checkout,owner_guard,ORIGINAL_OBJECTS,ORIGINAL_ELF
sha=lambda b:hashlib.sha256(b).hexdigest()
PINS={"aarch64-linux-gnu-ld":"bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a","aarch64-linux-gnu-gcc-14":"fb743ca27a77466c91da66047eec879a615993feaabd860aaf3750e7b222b131","qemu-aarch64":"73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943"}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--tool-root",type=Path,required=True);p.add_argument("--actual",type=Path,required=True);p.add_argument("--output",type=Path,required=True);argument(p,ROOT);a=p.parse_args();root=a.tool_root.resolve();actual=a.actual.resolve();out=a.output.resolve();repo=a.checkout.resolve();identity=enter_source(repo,a.source_profile)
    from profile import fixtures,admit
    from prove import prove
    from tools.qualify_hia_macos_arm64_scalar import _fixture_include
    from tools.qualify_hia_android_arm64_scalar import elf_function,validate_android_observer
    assert platform.machine()=="x86_64" and not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)) and int(next(x.split()[1] for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))*1024>=1<<30
    tool={k:root/"usr/bin"/k for k in PINS};assert {k:sha(v.read_bytes()) for k,v in tool.items()}==PINS
    summary=json.loads((actual/"summary.json").read_bytes());proof=json.loads((actual/"proof.json").read_bytes());assert summary["selected_source_identity"]==identity and len(summary["actual_accepted_rows"])==2 and len(proof["actual_proven_objects"])==2 and proof["all_unsat_queries"]==29
    out.mkdir();work=fixtures();texts=[];identities=[]
    for f,r,pf in zip(work,summary["actual_accepted_rows"],proof["actual_proven_objects"]):
        name=f["name"];assert name==r["fixture"]==pf["name"]
        source=actual/name/"actual.o";obj=source.read_bytes();assert sha(obj)==r["actual_object_sha256"]==ORIGINAL_OBJECTS[name]
        text=elf_function(obj,name,r["actual_text_bytes"]);assert sha(text)==r["actual_text_sha256"] and text==(actual/name/"actual.text").read_bytes()
        # Recheck actual supplied bytes, before any link/execute.
        assert {"name":name,**prove(f["document"],text)}==pf
        (out/(name+".o")).write_bytes(obj);texts.append(text);identities.append({"name":name,"actual_object_sha256":sha(obj),"actual_text_sha256":sha(text),"actual_text_bytes":len(text)})
    assert sum(len(f["cases"]) for f in work)==180
    (out/"fixture.inc").write_text(_fixture_include(work,texts))
    names=("android_arm64_scalar_observer.c","android_arm64_scalar_observer.S","android_arm64_scalar_link.ld","hia_linux_proc_maps.h","hia_linux_proc_maps_controls.c")
    source={k:(repo/"tools"/k).read_bytes() for k in names}
    for k,b in source.items():(out/k).write_bytes(b)
    # New explicit two-program fixture denominator only, original stock
    # 11/868 checker remains untouched. The same C observer body is reused.
    original=source[names[0]];old=b"COUNT(targets) == 11 && COUNT(cases) == 868";new=b"COUNT(targets) == 2 && COUNT(cases) == 180";assert original.count(old)==1
    adapted=original.replace(old,new);(out/"cfg-observer.c").write_bytes(adapted)
    assembly=source[names[1]];assert assembly.count(b"\n.endmacro\n")==1;(out/"gnu-observer.S").write_bytes(assembly.replace(b"\n.endmacro\n",b"\n.endm\n"))
    env=dict(os.environ,LD_LIBRARY_PATH=str(root/"usr/lib/x86_64-linux-gnu"));cross=root/"usr/aarch64-linux-gnu";base=[str(tool["aarch64-linux-gnu-gcc-14"]),"--sysroot="+str(root),"-B",str(cross/"bin")+"/","-B",str(root/"usr/lib/gcc-cross/aarch64-linux-gnu/14")+"/"]
    def run(label,cmd,timeout=35):
        z=subprocess.run(cmd,cwd=out,capture_output=True,env=env,timeout=timeout);(out/(label+".stdout")).write_bytes(z.stdout);(out/(label+".stderr")).write_bytes(z.stderr);assert z.returncode==0,(label,z.stderr.decode());return z.stdout
    cc=shutil.which("cc");assert cc
    run("map-compile",[cc,"-std=c11","-O2","-Wall","-Wextra","-Werror","hia_linux_proc_maps_controls.c","-o","mapping-controls"])
    assert run("map-controls",[str(out/"mapping-controls")],5)==b"HIA_PROC_MAPS_CONTROLS_PASS 24\n"
    flags=["-ffixed-x18","-mgeneral-regs-only","-ffreestanding","-nostdinc","-fno-builtin","-fno-stack-protector","-fno-pie","-fno-asynchronous-unwind-tables","-fno-unwind-tables","-O2","-Wall","-Wextra","-Werror","-std=c11"]
    run("observer-c",base+flags+["-Dobserver_main=stock_observer_main","-c","cfg-observer.c","-o","observer-c.o"])
    run("observer-s",base+["-c","gnu-observer.S","-o","observer-s.o"])
    gate=HERE.parent/"hia_arm64_guest_scalar_execution_20261224/resource_gate.c"
    assert sha(gate.read_bytes())=="af74436a8f572939d9e047ef78ff103ca6de6f268e72586b9f9f0cb6983bffec"
    run("resource-gate",base+flags+["-c",str(gate),"-o","resource-gate.o"])
    elf=out/"observer.elf";run("link",[str(tool["aarch64-linux-gnu-ld"]),"-m","aarch64linux","-static","-z","noexecstack","-z","max-page-size=65536","-T","android_arm64_scalar_link.ld","observer-c.o","observer-s.o","resource-gate.o",*[f["name"]+".o" for f in work],"-o",str(elf)],45)
    image=elf.read_bytes();assert len(image)==22664 and sha(image)==ORIGINAL_ELF;owner_guard();assert verify_checkout(repo,a.source_profile)==identity;assert all(elf_function(image,f["name"],len(t),executable=True)==t for f,t in zip(work,texts))
    env={k:v for k,v in os.environ.items() if not k.startswith(("QEMU_","LD_"))};o,g=caprun([str(tool["qemu-aarch64"]),"-cpu","max",str(elf)],out,env)
    observation=validate_android_observer(o.decode(),work,texts);assert observation.pop("android_integer_abi_observed");observation["linux_aarch64_integer_abi_observed"]=True
    assert elf.read_bytes()==image and all(sha((out/(r["name"]+".o")).read_bytes())==r["actual_object_sha256"] for r in identities)
    owner_guard();assert verify_checkout(repo,a.source_profile)==identity
    report={"selected_source_identity":identity,"actual_native_generated_objects":identities,"source_generation_summary_sha256":sha((actual/"summary.json").read_bytes()),"source_proof_sha256":sha((actual/"proof.json").read_bytes()),"actual_linked_elf_sha256":sha(image),"actual_linked_elf_bytes":len(image),"actual_original_host_guest_caps":True,"actual_gate":g,"actual_observation":observation,"actual_original_object_link_loaded_text_equal":True,"source_observer_sha256":{k:sha(b) for k,b in source.items()},"explicit_fixture_denominator":"2 programs; 180 cases; original stock source unchanged","adapted_observer_sha256":sha(adapted),"mapping_parser_controls":24,"actual_target_code_executed":True,"physical_arm64":False,"android_or_macos_execution":False,"production":False}
    (out/"summary.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
