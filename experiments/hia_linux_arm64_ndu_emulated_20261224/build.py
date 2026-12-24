"""Exact Linux AArch64 original object re-emission + genuine glibc link/observer."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))
from tools.qualify_hia_aarch64_ndu_word_object import SOURCE_SHA,CORE_SHA,EXPORTS
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from audit_link import audit,need
sha=lambda b:hashlib.sha256(b).hexdigest()

def main():
    a=argparse.ArgumentParser(description=__doc__)
    for k in ("source","tool-root","output"):a.add_argument("--"+k,type=Path,required=True)
    a.add_argument("--observer-profile",choices=("historical","dot-gcc14-named-objects"),default="historical")
    a=a.parse_args();out=a.output.resolve();out.mkdir(exist_ok=False)
    usr=a.tool_root.resolve()/"usr";cross=usr/"aarch64-linux-gnu";lib=cross/"lib"
    ld=usr/"bin/aarch64-linux-gnu-ld";gcc=usr/"bin/aarch64-linux-gnu-gcc-14"
    need(sha(ld.read_bytes())=="bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a"
      and sha(gcc.read_bytes())=="fb743ca27a77466c91da66047eec879a615993feaabd860aaf3750e7b222b131"
      and sha((lib/"libc.so.6").read_bytes())=="ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac",
         "exact authenticated cross tools and real target glibc")
    raw=a.source.read_bytes();need(sha(raw)==SOURCE_SHA,"exact original source")
    from hepta.hia_program_aarch64_direct import _reject_native_helper_selections
    _reject_native_helper_selections()
    p=assemble_program(raw);need(p.sha256==CORE_SHA,"exact original Core")
    m=emit_program_aarch64_direct(p,foreign_buffer_exports=EXPORTS)
    need(m.sha256=="ffdaa55d4fc724f40dc1a3e2e92b4e1f8d5bda463110fcad0ac47d1e470164ba","previous exact Linux A64 object unchanged")
    obj=out/"ndu.aarch64-linux.o";obj.write_bytes(m.object_bytes)
    version=out/"exports.map";version.write_text("{ global: final_response_owner_128k; final_response_owner_1m; local: *; };\n")
    dso=out/"libndu_linux_aarch64.so";exe=out/"observer_linux_aarch64"
    env=dict(os.environ,LD_LIBRARY_PATH=str(usr/"lib/x86_64-linux-gnu"))
    commands=[]
    def run(label,args):
        q=subprocess.run(args,capture_output=True,env=env,timeout=60)
        (out/(label+".stdout")).write_bytes(q.stdout);(out/(label+".stderr")).write_bytes(q.stderr)
        commands.append({"id":label,"exit":q.returncode,"stdout_sha256":sha(q.stdout),"stderr_sha256":sha(q.stderr)})
        need(q.returncode==0,label+" failed")
    run("linux-glibc-link",[str(ld),"-shared","-z","defs","-z","noexecstack","-z","relro","-z","now",
        "--version-script",str(version),"-soname","libndu_linux_aarch64.so","-rpath-link",str(lib),
        str(obj),str(lib/"libc.so.6"),"-o",str(dso)])
    common=[str(gcc),"--sysroot="+str(usr.parent),"-B",str(cross/"bin")+"/",
        "-B",str(usr/"lib/gcc-cross/aarch64-linux-gnu/14")+"/","-isystem",str(cross/"include"),
        "-L",str(lib),"-O2","-fPIE","-Wall","-Wextra","-Werror"]
    link=["-pie","-Wl,-z,noexecstack,-z,relro,-z,now"]
    if a.observer_profile=="historical":
        # Preserve the historical command and exact pin path.
        run("independent-observer",[str(gcc),"--sysroot="+str(usr.parent),"-B",str(cross/"bin")+"/",
            "-B",str(usr/"lib/gcc-cross/aarch64-linux-gnu/14")+"/","-isystem",str(cross/"include"),
            "-L",str(lib),"-O2","-fPIE","-pie","-Wall","-Wextra","-Werror","-Wl,-z,noexecstack,-z,relro,-z,now",
            str(HERE/"observer.c"),str(HERE/"observer.S"),"-o",str(exe),"-ldl"])
    else:
        # Avoid compiler-randomized temporary assembly FILE symbol names.
        def named(directory,prefix):
            obj=directory/"observer-c.o";asm=directory/"observer-asm.o";target=directory/exe.name
            run(prefix+"-c",common+["-c",str(HERE/"observer.c"),"-o",str(obj)])
            run(prefix+"-assembly",common+["-c",str(HERE/"observer.S"),"-o",str(asm)])
            run(prefix+"-link",common+link+[str(obj),str(asm),"-o",str(target),"-ldl"])
            return {x.name:sha(x.read_bytes()) for x in (obj,asm,target)}
        exact=named(out,"observer-named")
        repeat=out/"repeat-named";repeat.mkdir()
        need(named(repeat,"observer-named-repeat")==exact,"two independent named observer builds byte-identical")
    report=audit(obj.read_bytes(),dso.read_bytes())
    (out/"audit.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    report.update({"observer_sha256":sha(exe.read_bytes()),"observer_c_sha256":sha((HERE/"observer.c").read_bytes()),
                   "observer_s_sha256":sha((HERE/"observer.S").read_bytes()),"source_sha256":SOURCE_SHA,
                   "core_sha256":CORE_SHA,"commands":commands})
    if a.observer_profile!="historical":
        report.update({"explicit_observer_profile":a.observer_profile,"named_observer_artifacts":exact,
                       "two_independent_named_builds_byte_identical":True,"historical_observer_receipt_inherited":False})
    (out/"build.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
