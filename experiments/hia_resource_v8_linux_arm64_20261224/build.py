"""Existing direct Linux ARM64 backend on exact original immutable v8 scalar resource."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

import argparse,hashlib,json,os,shutil,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from source_custody import admit_resource_source,hosted_owner_guard
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from audit_link import audit
sha=lambda b:hashlib.sha256(b).hexdigest()
SOURCE="c66b6bb83bdfe6dea50c5e7499e0f7eb437aa56a84b80367ac0e070f6e721143"
CORE="18171a88b3f6bcb8c2855d76a17335f1e94bfdd5d83f842deb26dc3789ec9e02"
OBJECT="92ebf3276ea1035963d86893e293e2489e986c5e9821a17b857f013bc9c5f0e4"
DSO="63f23a92c81e4aaa98008b67d6c56f63adc97cd25d7b9eb0d4bfe3ec2a7adef7"
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ("source","tool-root","output"):ap.add_argument("--"+k,type=Path,required=True)
    ap.add_argument("--observer-profile",choices=("historical","dot-gcc14-named-objects"),default="historical")
    a=ap.parse_args();out=a.output.resolve();assert not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30))
    root=a.tool_root.resolve();usr=root/"usr";cross=usr/"aarch64-linux-gnu";lib=cross/"lib";ld=usr/"bin/aarch64-linux-gnu-ld";gcc=usr/"bin/aarch64-linux-gnu-gcc-14"
    assert (sha(ld.read_bytes()),sha(gcc.read_bytes()),sha((lib/"libc.so.6").read_bytes()))==("bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a","fb743ca27a77466c91da66047eec879a615993feaabd860aaf3750e7b222b131","ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac")
    src=a.source.read_bytes();p=admit_resource_source(src);assert sha(src)==SOURCE and p.sha256==CORE
    d=p.as_dict();assert len(d["functions"])==12 and all(not f["effects"] for f in d["functions"]) and len(p.scalar_entrypoints)==3 and sum(len(f["blocks"]) for f in d["functions"])==30 and sum(len(b["ops"]) for f in d["functions"] for b in f["blocks"])==4319
    m=emit_program_aarch64_direct(p);hosted_owner_guard();assert m.sha256==OBJECT and m.target=="aarch64-unknown-linux-gnu";out.mkdir()
    obj=out/"resource.o";obj.write_bytes(m.object_bytes);dso=out/"libresource_arm64.so";vers=out/"exports.map";vers.write_text("{ global: source_plan_byte_length; source_plan_word_count; source_plan_word; local: *; };\n")
    env=dict(os.environ,LD_LIBRARY_PATH=str(usr/"lib/x86_64-linux-gnu"))
    def run(n,args):
        r=subprocess.run(args,capture_output=True,env=env,timeout=60);(out/(n+".stdout")).write_bytes(r.stdout);(out/(n+".stderr")).write_bytes(r.stderr);assert r.returncode==0 and not r.stdout and not r.stderr
    run("link",[str(ld),"-shared","-z","defs","-z","noexecstack","-z","relro","-z","now","--version-script",str(vers),"-soname","libresource_arm64.so","-rpath-link",str(lib),str(obj),str(lib/"libc.so.6"),"-o",str(dso)])
    assert sha(dso.read_bytes())==DSO;report=audit(obj.read_bytes(),dso.read_bytes())
    asm=HERE.parent/"hia_linux_arm64_ndu_emulated_20261224/observer.S";observer=out/"observer"
    if a.observer_profile=="historical":
        run("observer",[str(gcc),"--sysroot="+str(root),"-B",str(cross/"bin")+"/","-B",str(usr/"lib/gcc-cross/aarch64-linux-gnu/14")+"/","-isystem",str(cross/"include"),"-L",str(lib),"-O2","-fPIE","-pie","-Wall","-Wextra","-Werror","-Wl,-z,noexecstack,-z,relro,-z,now",str(HERE/"observer.c"),str(asm),"-o",str(observer),"-ldl"])
    else:
        common=[str(gcc),"--sysroot="+str(root),"-B",str(cross/"bin")+"/","-B",str(usr/"lib/gcc-cross/aarch64-linux-gnu/14")+"/","-isystem",str(cross/"include"),"-L",str(lib),"-O2","-fPIE","-Wall","-Wextra","-Werror"]
        def named(directory,prefix):
            cobj=directory/"observer-c.o";sobj=directory/"observer-asm.o";exe=directory/observer.name
            run(prefix+"-c",common+["-c",str(HERE/"observer.c"),"-o",str(cobj)])
            run(prefix+"-assembly",common+["-c",str(asm),"-o",str(sobj)])
            run(prefix+"-link",common+["-pie","-Wl,-z,noexecstack,-z,relro,-z,now",str(cobj),str(sobj),"-o",str(exe),"-ldl"])
            return {x.name:sha(x.read_bytes()) for x in (cobj,sobj,exe)}
        exact=named(out,"named");repeat=out/"repeat-named";repeat.mkdir()
        assert named(repeat,"named-repeat")==exact
    report.update({"source_sha256":SOURCE,"core_sha256":CORE,"observer_sha256":sha(observer.read_bytes()),"observer_c_sha256":sha((HERE/"observer.c").read_bytes()),"observer_assembly_sha256":sha(asm.read_bytes()),"source_functions":12,"source_blocks":30,"source_operations":4319,"source_effects_empty":True})
    if a.observer_profile!="historical":
        report.update({"explicit_observer_profile":a.observer_profile,"named_observer_artifacts":exact,
                       "two_independent_named_builds_byte_identical":True,"historical_observer_receipt_inherited":False})
    (out/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
