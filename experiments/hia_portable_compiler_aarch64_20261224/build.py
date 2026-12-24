"""Exact #1533 stock AArch64 compiler object/admission and genuine Linux link."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys
from collections import Counter
from source_custody import argument,admit_source,verify_checkout,owner_guard
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sha=lambda b:hashlib.sha256(b).hexdigest()
HEAD="b087fad13647e93f6029e77a05475b8426cc5005"
TREE="54b843a4cdd87487411b4a23dc34c807e05dbe8f"
SOURCE="30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35"
CORE="9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e"
CONTRACT="d6a700ade5614a24bccbebb2c2add1b717fbe088cf38c9587893e02a33d3225b"
OBJECT="2a84ca56277bcda484b4cb25cb512ee88d8caf6f00b525f6f063974eb91f5a24"
DEFAULT="4f790b588f03aa42b2ce73160318dbcc0a703adb7d8c952ef03d23ed8faa131d"
DSO="9118c4fc087fe8780c5b2c1ec463e2bf095b598419199354b3c57bb12fbeedff"
def main():
    a=argparse.ArgumentParser(description=__doc__)
    for k in ("checkout","tool-root","output"):a.add_argument("--"+k,type=Path,required=True)
    argument(a)
    n=a.parse_args();repo=n.checkout.resolve();out=n.output.resolve();assert not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30))
    p,identity=admit_source(repo,n.source_profile)
    from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct,compile_program_aarch64_direct,SUPPORTED_OPCODES,_TYPES
    doc=p.as_dict();fs=doc["functions"];o=Counter(op["op"] for f in fs for b in f["blocks"] for op in b["ops"])
    types=set(x["type"] for f in fs for x in f["params"])|set(t for f in fs for t in f["returns"])|set(x["type"] for f in fs for b in f["blocks"] for x in b["params"]+[v for op in b["ops"] for v in op["out"]])
    assert not set(o)-SUPPORTED_OPCODES and not types-_TYPES
    default=emit_program_aarch64_direct(p);assert default.sha256==DEFAULT and "f0" not in default.exports
    m=emit_program_aarch64_direct(p,foreign_buffer_exports=(("f0",1<<20),));assert m.sha256==OBJECT and "f0" in m.exports
    out.mkdir();obj=out/"compiler-aarch64.o";compile_program_aarch64_direct(m,program=p,output=obj);assert sha(obj.read_bytes())==OBJECT
    owner_guard();assert verify_checkout(repo,n.source_profile)==identity
    rep={"selected_source_identity":identity,"original_source_head":identity["source_head"],"original_source_tree":identity["source_tree"],"original_contract_sha256":identity["contract_sha256"],"original_source_members":identity["source_files"],"original_source_sha256":SOURCE,"original_core_sha256":CORE,"functions":len(fs),"blocks":sum(len(f["blocks"]) for f in fs),"operations":sum(o.values()),"opcode_counts":dict(sorted(o.items())),"types":sorted(types),"unsupported_opcodes":[],"unsupported_types":[],"stock_default_object_sha256":DEFAULT,"stock_default_exports":list(default.exports),"stock_default_original_f0_export":False,"stock_selected_profile":m.profile,"stock_selected_object_sha256":m.sha256,"stock_selected_exports":list(m.exports),"stock_selected_foreign_manifest":[list(x) for x in m.foreign_buffer_exports],"actual_text_sha256":sha(m.text_bytes),"actual_text_bytes":len(m.text_bytes),"max_frame":max(m.function_frames,key=lambda r:r[1]),"source_identity":dict(m.source_identity),"no_backend_source_change":True}
    (out/"object-report.json").write_text(json.dumps(rep,indent=2,sort_keys=True)+"\n")
    # Actual genuine Linux target link and independent observer only.
    tool=n.tool_root.resolve();usr=tool/"usr";cross=usr/"aarch64-linux-gnu";lib=cross/"lib";ld=usr/"bin/aarch64-linux-gnu-ld";gcc=usr/"bin/aarch64-linux-gnu-gcc-14"
    assert (sha(ld.read_bytes()),sha(gcc.read_bytes()),sha((lib/"libc.so.6").read_bytes()))==("bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a","fb743ca27a77466c91da66047eec879a615993feaabd860aaf3750e7b222b131","ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac")
    dso=out/"libcompiler_arm64.so";vers=out/"exports.map";vers.write_text("{ global: f0; local: *; };\n")
    env=dict(os.environ,LD_LIBRARY_PATH=str(usr/"lib/x86_64-linux-gnu"))
    def run(k,args):
        z=subprocess.run(args,capture_output=True,env=env,timeout=60);(out/(k+".stdout")).write_bytes(z.stdout);(out/(k+".stderr")).write_bytes(z.stderr);assert z.returncode==0 and not z.stdout and not z.stderr
    run("link",[str(ld),"-shared","-z","defs","-z","noexecstack","-z","relro","-z","now","--version-script",str(vers),"-soname","libcompiler_arm64.so","-rpath-link",str(lib),str(obj),str(lib/"libc.so.6"),"-o",str(dso)]);assert sha(dso.read_bytes())==DSO
    asm=HERE.parent/"hia_linux_arm64_ndu_emulated_20261224/observer.S";observer=out/"observer-gated"
    assert sha(asm.read_bytes())=="46b37d2673dc22ba8fececb708d0fe45b2903bf452fd8843f44e175efc1e2d8b" and sha((HERE/"observer.c").read_bytes())=="cb38ecc186641895258e7810187898495598379e3a5c01b529ec6daac6503689"
    if n.source_profile=="historical-1533":
        run("observer",[str(gcc),"--sysroot="+str(tool),"-B",str(cross/"bin")+"/","-B",str(usr/"lib/gcc-cross/aarch64-linux-gnu/14")+"/","-isystem",str(cross/"include"),"-L",str(lib),"-O2","-fPIE","-pie","-Wall","-Wextra","-Werror","-Wl,-z,noexecstack,-z,relro,-z,now",str(HERE/"observer.c"),str(asm),"-o",str(observer),"-ldl"])
    else:
        common=[str(gcc),"--sysroot="+str(tool),"-B",str(cross/"bin")+"/","-B",str(usr/"lib/gcc-cross/aarch64-linux-gnu/14")+"/","-isystem",str(cross/"include"),"-L",str(lib)]
        co=out/"observer-c.o";ao=out/"observer-s.o"
        run("observer-c",common+["-O2","-fPIE","-Wall","-Wextra","-Werror","-c",str(HERE/"observer.c"),"-o",str(co)])
        run("observer-s",common+["-fPIE","-c",str(asm),"-o",str(ao)])
        run("observer",common+["-pie","-Wl,-z,noexecstack,-z,relro,-z,now",str(co),str(ao),"-o",str(observer),"-ldl"])
    owner_guard();assert verify_checkout(repo,n.source_profile)==identity
    rep2={"object_sha256":OBJECT,"dso_sha256":DSO,"observer_rebuilt_sha256":sha(observer.read_bytes()),"observer_source_sha256":sha((HERE/"observer.c").read_bytes()),"observer_assembly_sha256":sha(asm.read_bytes()),"selected_source_identity":identity,"stock_source_unchanged":True,"actual_native_arm64_selfhosting":False,"actual_arm64_target_code_produced":False}
    (out/"build-report.json").write_text(json.dumps(rep2,indent=2,sort_keys=True)+"\n");print(json.dumps(rep2,sort_keys=True))
if __name__=="__main__":main()
