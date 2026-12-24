"""Build the authored HIA lowerer, never compile its target output through C/LLVM."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

import argparse,builtins,hashlib,json,os,shutil,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from pure_custody import argument,enter_source,verify_checkout,owner_guard
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--tool-root",type=Path,required=True);p.add_argument("--out",type=Path,required=True);argument(p,ROOT);a=p.parse_args();o=a.out.resolve();root=a.tool_root.resolve();repo=a.checkout.resolve();identity=enter_source(repo,a.source_profile)
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct,compile_program_aarch64_direct
    from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
    from experiments.hia_arm64_host_scalar_codegen_20261224 import audit_link
    assert not o.exists() and shutil.disk_usage(o.parent).free>=int(3.5*(1<<30))
    raw=(HERE/"arm64_pure_cfg.hepta").read_bytes();core=assemble_program(raw);d=core.as_dict()
    assert sha(raw)=="c33c88273eb2dde5ea2dccf3c5e64559e912276bbd256aba49150d16d2b09fe7" and core.sha256=="ded1c12303367bf935953d7c365f73e027571771387a866f0740648c03adb541"
    o.mkdir();(o/"core.json").write_bytes(core.canonical_bytes)
    original_import=builtins.__import__;original_popen=subprocess.Popen
    def guarded(name,*args,**kwargs):
        if any(x in name for x in ("llvm","hia_program_native","hia_machine_x64")):raise AssertionError("unselected backend import "+name)
        return original_import(name,*args,**kwargs)
    def no_process(*args,**kwargs):raise AssertionError("external object producer launched")
    try:
        builtins.__import__=guarded;subprocess.Popen=no_process
        image=emit_program_aarch64_direct(core,foreign_buffer_exports=(("f0",1<<20),))
        compile_program_aarch64_direct(image,program=core,output=o/"lowerer.o")
    finally:builtins.__import__=original_import;subprocess.Popen=original_popen
    obj=(o/"lowerer.o").read_bytes();assert obj==image.object_bytes and sha(obj)=="1426613c3431f3e53f8af9937437e5700f7eee7a089209f58195bc29e2ffee36"
    cross=root/"usr/aarch64-linux-gnu";lib=cross/"lib/libc.so.6";ld=root/"usr/bin/aarch64-linux-gnu-ld"
    assert sha(ld.read_bytes())=="bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a" and sha(lib.read_bytes())=="ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac"
    (o/"exports.map").write_text("{ global: f0; local: *; };\n")
    env=dict(os.environ,LD_LIBRARY_PATH=str(root/"usr/lib/x86_64-linux-gnu"))
    z=subprocess.run([str(ld),"-shared","-z","defs","-z","noexecstack","-z","relro","-z","now","--version-script",str(o/"exports.map"),"-soname","lowerer.so","-rpath-link",str(lib.parent),str(o/"lowerer.o"),str(lib),"-o",str(o/"lowerer.so")],capture_output=True,env=env,timeout=45)
    (o/"link.stdout").write_bytes(z.stdout);(o/"link.stderr").write_bytes(z.stderr);assert z.returncode==0 and not z.stdout and not z.stderr
    parsed=Elf(obj,1);rel=parsed.relocs(".rela.text",parsed.symbols);spans=len(parsed.defs);inside=sum(v[1] in parsed.defs for v in rel.values());outside=len(rel)-inside
    # Reuse unchanged exact structural audit. Inventory counts are separately
    # reviewed against the complete immutable authored object and reported.
    assert (spans,inside,outside)==(20,95,14)
    audit_link.INVENTORIES["author_cfg"]=(20,95,14)
    linked=(o/"lowerer.so").read_bytes();assert sha(linked)=="7a5689e0ec81a16f9e5f4f075dd5037b5943726c9be26e42e1adec7afd390ce0"
    link=audit_link.audit(obj,linked,"author_cfg")
    owner_guard();assert verify_checkout(repo,a.source_profile)==identity
    report={"selected_source_identity":identity,"source_sha256":sha(raw),"core_sha256":core.sha256,"source_functions":len(d["functions"]),"source_blocks":sum(len(f["blocks"]) for f in d["functions"]),"source_ops":sum(len(b["ops"]) for f in d["functions"] for b in f["blocks"]),"target_object_compiler_used":False,"actual_object_bytes":len(obj),"actual_DSO_bytes":(o/"lowerer.so").stat().st_size,"link":link,"source_profile":"HCFG6401 experimental pure u64 CFG"}
    (o/"build.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
