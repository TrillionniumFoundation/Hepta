"""Real AArch64 static link, independent proof and capped target of native module objects."""
import argparse,hashlib,importlib.util,json,os,platform,shutil,struct,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(HERE.parent/"hia_aarch64_stock_pure_cfg_20261224"))
from qualify import caprun
from validate import bind
from experiments.hia_arm64_authored_modular_pure_20261224.validate import link_bind
sys.path.append(str(HERE.parent/'hia_arm64_authored_modular_pure_20261224'))
from experiments.hia_arm64_authored_modular_pure_20261224.profile import fixtures,admit
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
old=HERE.parent/'hia_arm64_authored_calls_cfg_20261224/prove.py'
spec=importlib.util.spec_from_file_location('old_pure_proof',old);m=importlib.util.module_from_spec(spec)
# The old proof imports its own HCFG6402 admission; bind that exact original
# implementation, not the new hosted workspace wrapper.
from experiments.hia_arm64_authored_modular_pure_20261224 import profile as current
saved=sys.modules.get('profile');sys.modules['profile']=current.old
try:spec.loader.exec_module(m)
finally:
    if saved is None:sys.modules.pop('profile',None)
    else:sys.modules['profile']=saved
prove=m.prove
from tools.qualify_hia_macos_arm64_scalar import _fixture_include
from tools.qualify_hia_android_arm64_scalar import elf_function,validate_android_observer
sha=lambda b:hashlib.sha256(b).hexdigest()
PINS={"aarch64-linux-gnu-ld":"bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a","aarch64-linux-gnu-gcc-14":"fb743ca27a77466c91da66047eec879a615993feaabd860aaf3750e7b222b131","qemu-aarch64":"73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943"}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--tool-root",type=Path,required=True);p.add_argument("--actual",type=Path,required=True);p.add_argument("--prior-image",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();root=a.tool_root.resolve();actual=a.actual.resolve();out=a.output.resolve()
    assert platform.machine()=="x86_64" and not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)) and int(next(x.split()[1] for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))*1024>=1<<30
    tool={k:root/"usr/bin"/k for k in PINS};assert {k:sha(v.read_bytes()) for k,v in tool.items()}==PINS
    summary=json.loads((actual/'summary.json').read_bytes());assert len(summary['actual_rows'])==2 and summary['actual_helper_calls']==22
    prior=a.prior_image.read_bytes();assert sha(prior)=='4519ecd5340cc8bbe9701c4f21d3fa9f2fd6e47070f2b02614daba0e6b3b873c'
    source=HERE.parent/'hia_arm64_authored_modular_pure_20261224/evidence/actual-generated';out.mkdir();work=[];texts=[];identities=[];pairs=[];link_names=[];source_work=fixtures()
    for f,r in zip(source_work,summary['actual_rows']):
        name=f['name'];root_name,callee=[k['name'] for k in f['cases']];objs=[(source/(n+'.o')).read_bytes() for n in (root_name,callee)];site=r['actual_CALL26_site'];obj=(actual/(name+'.o')).read_bytes();linked,receipt=bind(obj,*objs,root_name,callee,site);assert all(r[k]==v for k,v in receipt.items())
        assert linked==[elf_function(prior,n,288,executable=True) for n in (root_name,callee)]
        texts+=linked;work+=f['cases'];pairs.append((f,r,objs,site));(out/(name+'.o')).write_bytes(obj);link_names.append(name+'.o');identities.append(receipt)
    assert sum(len(f['cases']) for f in work)==196
    (out/"fixture.inc").write_text(_fixture_include(work,texts))
    names=("android_arm64_scalar_observer.c","android_arm64_scalar_observer.S","android_arm64_scalar_link.ld","hia_linux_proc_maps.h","hia_linux_proc_maps_controls.c")
    source={k:(ROOT/"tools"/k).read_bytes() for k in names}
    for k,b in source.items():(out/k).write_bytes(b)
    # New explicit two-program fixture denominator only, original stock
    # 11/868 checker remains untouched. The same C observer body is reused.
    original=source[names[0]];old=b"COUNT(targets) == 11 && COUNT(cases) == 868";new=b"COUNT(targets) == 4 && COUNT(cases) == 196";assert original.count(old)==1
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
    elf=out/"observer.elf";run("link",[str(tool["aarch64-linux-gnu-ld"]),"-m","aarch64linux","-static","-z","noexecstack","-z","max-page-size=65536","-T","android_arm64_scalar_link.ld","observer-c.o","observer-s.o","resource-gate.o",*link_names,"-o",str(elf)],45)
    image=elf.read_bytes();assert all(elf_function(image,f['name'],len(t),executable=True)==t for f,t in zip(work,texts))
    proof_rows=[];relocation_rows=[];mutants=0;wrong_target=0
    for f,r,objs,site in pairs:
        root_name,callee=[v['name'] for v in f['cases']];linked,rel=link_bind(image,*objs,root_name,callee,site);relocation_rows.append(rel)
        core,wire=admit(f['workspace']);actual_text=b''.join(linked);proof=prove(core.as_dict(),actual_text);proof_rows.append(proof)
        # Arithmetic semantic counterexample and a wrong linked call target.
        bad=bytearray(actual_text);at=bad.find(struct.pack('<I',0x9b0a7d2b));assert at>=0;struct.pack_into('<I',bad,at,0x8b0a012b)
        try:prove(core.as_dict(),bytes(bad))
        except ValueError as ex:assert 'sat' in str(ex);mutants+=1
        else:raise AssertionError('wrong arithmetic admitted')
        bad=bytearray(actual_text);struct.pack_into('<I',bad,site,0x94000000)
        try:prove(core.as_dict(),bytes(bad))
        except (AssertionError,ValueError):wrong_target+=1
        else:raise AssertionError('wrong call target admitted')
    proof_data={'actual_proof_rows':proof_rows,'actual_link_relocations':relocation_rows,'all_input_unsat':sum(len(x['function_results']) for x in proof_rows),'actual_semantic_mutants_sat':mutants,'actual_wrong_targets_refused':wrong_target,'mutants_executed':False}
    (out/'proof.json').write_text(json.dumps(proof_data,indent=2,sort_keys=True)+'\n')
    env={k:v for k,v in os.environ.items() if not k.startswith(("QEMU_","LD_"))};o,g=caprun([str(tool["qemu-aarch64"]),"-cpu","max",str(elf)],out,env)
    observation=validate_android_observer(o.decode(),work,texts);assert observation.pop("android_integer_abi_observed");observation["linux_aarch64_integer_abi_observed"]=True
    assert elf.read_bytes()==image and all(sha((out/(r["caller"]+".o")).read_bytes())==r["actual_resolved_object_sha256"] for r in identities)
    report={"actual_native_resolved_objects":identities,"actual_prior_independent_GNU_resolved_text_equal":True,"actual_prior_independent_GNU_final_sha256":sha(prior),"host_linker_resolves_target_body_relocations":False,"source_generation_summary_sha256":sha((actual/"summary.json").read_bytes()),"actual_linked_proof_sha256":sha((out/"proof.json").read_bytes()),"actual_relocation_validation":relocation_rows,"all_input_unsat":proof_data["all_input_unsat"],"actual_linked_elf_sha256":sha(image),"actual_linked_elf_bytes":len(image),"actual_original_host_guest_caps":True,"actual_gate":g,"actual_observation":observation,"actual_original_nonrelocation_object_to_loaded_text_equal":True,"actual_native_resolved_object_complete_text_to_loaded_equal":True,"actual_complete_linked_text_loaded_equal":True,"source_observer_sha256":{k:sha(b) for k,b in source.items()},"explicit_fixture_denominator":"two module graphs; four callable symbol ranges;196 cases; original stock source unchanged","adapted_observer_sha256":sha(adapted),"mapping_parser_controls":24,"actual_target_code_executed":True,"physical_arm64":False,"android_or_macos_execution":False,"production":False}
    (out/"summary.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
