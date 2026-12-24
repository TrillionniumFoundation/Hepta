"""Actual native-generated two CFG objects, exact independent observer and original caps."""
import argparse,hashlib,json,os,platform,shutil,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(HERE.parent/"hia_aarch64_stock_pure_cfg_20261224"))
from qualify import caprun
from profile import fixtures,admit
from prove import prove

from tools.qualify_hia_android_arm64_scalar import elf_function,validate_android_observer
sha=lambda b:hashlib.sha256(b).hexdigest()
PINS={"aarch64-linux-gnu-ld":"bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a","aarch64-linux-gnu-gcc-14":"fb743ca27a77466c91da66047eec879a615993feaabd860aaf3750e7b222b131","qemu-aarch64":"73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943"}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--tool-root",type=Path,required=True);p.add_argument("--actual",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();root=a.tool_root.resolve();actual=a.actual.resolve();out=a.output.resolve()
    assert platform.machine()=="x86_64" and not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)) and int(next(x.split()[1] for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))*1024>=1<<30
    tool={k:root/"usr/bin"/k for k in PINS};assert {k:sha(v.read_bytes()) for k,v in tool.items()}==PINS
    summary=json.loads((actual/"summary.json").read_bytes());proof=json.loads((actual/"proof.json").read_bytes());assert len(summary["actual_accepted_rows"])==2 and len(proof["proof_rows"])==2 and proof["actual_all_input_queries_unsat"]==110
    out.mkdir();work=fixtures();texts=[];identities=[]
    for f,r,pf in zip(work,summary["actual_accepted_rows"],proof["proof_rows"]):
        name=f["name"];assert name==r["fixture"]==pf["name"]
        source=actual/name/"actual.o";obj=source.read_bytes();assert sha(obj)==r["actual_object_sha256"]
        text=elf_function(obj,name,r["actual_text_bytes"]);assert sha(text)==r["actual_text_sha256"] and text==(actual/name/"actual.text").read_bytes()
        # Recheck actual supplied bytes, before any link/execute.
        assert {"name":name,**prove(f["document"],text)}==pf
        (out/(name+".o")).write_bytes(obj);texts.append(text);identities.append({"name":name,"actual_object_sha256":sha(obj),"actual_text_sha256":sha(text),"actual_text_bytes":len(text)})
    assert sum(len(f["cases"]) for f in work)==98
    lines=[];targets=[];cases=[]
    for i,(f,t) in enumerate(zip(work,texts)):
        name=f["name"];lines.append("extern uint64_t "+name+"("+",".join(["uint64_t"]*9)+");")
        lines.append("static uint64_t call_"+str(i)+"(const uint64_t *a){return "+name+"("+",".join("a["+str(j)+"]" for j in range(9))+");}")
        lines.append("static const unsigned char text_"+str(i)+"[]={"+",".join(map(str,t))+"};")
        targets.append("{(const unsigned char *)(uintptr_t)&"+name+",text_"+str(i)+","+str(len(t))+",call_"+str(i)+"}")
        for r in f["cases"]:cases.append("{"+str(i)+",{"+",".join("UINT64_C("+str(x)+")" for x in r["arguments"])+"},UINT64_C("+str(r["expected"]) +")}")
    lines+=["static const struct target targets[]={"+",".join(targets)+"};","static const struct test_case cases[]={"+",".join(cases)+"};"]
    (out/"fixture.inc").write_text("\n".join(lines)+"\n")
    names=("android_arm64_scalar_observer.c","android_arm64_scalar_observer.S","android_arm64_scalar_link.ld","hia_linux_proc_maps.h","hia_linux_proc_maps_controls.c")
    source={k:(ROOT/"tools"/k).read_bytes() for k in names}
    for k,b in source.items():(out/k).write_bytes(b)
    # Exact independent stock observer body adapted only for new nine-word
    # context and fixture denominator. Separate authored ABI assembly below.
    original=source[names[0]];old=b"COUNT(targets) == 11 && COUNT(cases) == 868";new=b"COUNT(targets) == 2 && COUNT(cases) == 98";assert original.count(old)==1
    assert original.count(b"arguments[6]")==2 and original.count(b"observation) == 56")==1 and original.count(b"sizeof(struct context) == 184")==1 and original.count(b"i < 6; ++i) context.arguments")==1
    adapted=original.replace(old,new).replace(b"arguments[6]",b"arguments[9]").replace(b"observation) == 56",b"observation) == 80").replace(b"sizeof(struct context) == 184",b"sizeof(struct context) == 208").replace(b"i < 6; ++i) context.arguments",b"i < 9; ++i) context.arguments")
    (out/"cfg-observer.c").write_bytes(adapted)
    (out/"gnu-observer.S").write_bytes((HERE.parent/"hia_arm64_authored_stack_args_20261224/observer.S").read_bytes())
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
    image=elf.read_bytes();assert all(elf_function(image,f["name"],len(t),executable=True)==t for f,t in zip(work,texts))
    env={k:v for k,v in os.environ.items() if not k.startswith(("QEMU_","LD_"))};o,g=caprun([str(tool["qemu-aarch64"]),"-cpu","max",str(elf)],out,env)
    observation=validate_android_observer(o.decode(),work,texts);assert observation.pop("android_integer_abi_observed");observation["linux_aarch64_integer_abi_observed"]=True
    assert elf.read_bytes()==image and all(sha((out/(r["name"]+".o")).read_bytes())==r["actual_object_sha256"] for r in identities)
    report={"actual_native_generated_objects":identities,"source_generation_summary_sha256":sha((actual/"summary.json").read_bytes()),"source_proof_sha256":sha((actual/"proof.json").read_bytes()),"actual_linked_elf_sha256":sha(image),"actual_linked_elf_bytes":len(image),"actual_original_host_guest_caps":True,"actual_gate":g,"actual_observation":observation,"actual_original_object_link_loaded_text_equal":True,"source_observer_sha256":{k:sha(b) for k,b in source.items()},"explicit_fixture_denominator":"2 programs; 98 cases; original stock source unchanged","adapted_observer_sha256":sha(adapted),"mapping_parser_controls":24,"actual_ninth_stack_argument_and_neighbor_canary_preserved_all_cases":True,"independent_assembly_sha256":sha((HERE.parent/"hia_arm64_authored_stack_args_20261224/observer.S").read_bytes()),"actual_target_code_executed":True,"physical_arm64":False,"android_or_macos_execution":False,"production":False}
    (out/"summary.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
