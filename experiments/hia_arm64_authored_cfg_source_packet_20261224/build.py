"""Build the authored HIA lowerer, never compile its target output through C/LLVM."""
import argparse,builtins,hashlib,json,os,shutil,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct,compile_program_aarch64_direct
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
from experiments.hia_arm64_host_scalar_codegen_20261224 import audit_link
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--tool-root",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();o=a.out.resolve();root=a.tool_root.resolve();assert not o.exists() and shutil.disk_usage(o.parent).free>=int(3.5*(1<<30))
    raw=(HERE/"arm64_cfg_packet.hepta").read_bytes();core=assemble_program(raw);d=core.as_dict()
    assert sha(raw)=="029343b56c0ed1370d22c5fe83dfa0584b4a9653732acee23fd7bb9518c5f016" and core.sha256=="d4f7a20ead946e414eb443f7a2a49c71818cb29ef4960652a95594fd01dc838c"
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
    obj=(o/"lowerer.o").read_bytes();assert obj==image.object_bytes and sha(obj)=="6f6ffe26d4ede48807b9358dc0622a1f5e53bc31f952d613c7fc2485887c85d4"
    cross=root/"usr/aarch64-linux-gnu";lib=cross/"lib/libc.so.6";ld=root/"usr/bin/aarch64-linux-gnu-ld"
    assert sha(ld.read_bytes())=="bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a" and sha(lib.read_bytes())=="ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac"
    (o/"exports.map").write_text("{ global: f0; local: *; };\n")
    env=dict(os.environ,LD_LIBRARY_PATH=str(root/"usr/lib/x86_64-linux-gnu"))
    z=subprocess.run([str(ld),"-shared","-z","defs","-z","noexecstack","-z","relro","-z","now","--version-script",str(o/"exports.map"),"-soname","lowerer.so","-rpath-link",str(lib.parent),str(o/"lowerer.o"),str(lib),"-o",str(o/"lowerer.so")],capture_output=True,env=env,timeout=45)
    (o/"link.stdout").write_bytes(z.stdout);(o/"link.stderr").write_bytes(z.stderr);assert z.returncode==0 and not z.stdout and not z.stderr
    parsed=Elf(obj,1);rel=parsed.relocs(".rela.text",parsed.symbols);spans=len(parsed.defs);inside=sum(v[1] in parsed.defs for v in rel.values());outside=len(rel)-inside
    # Reuse unchanged exact structural audit. Inventory counts are separately
    # reviewed against the complete immutable authored object and reported.
    assert (spans,inside,outside)==(40,421,38)
    audit_link.INVENTORIES["author_cfg"]=(40,421,38)
    linked=(o/"lowerer.so").read_bytes();assert sha(linked)=="ec91ea74f549e2e1d7515b7a8c9145f6a438da2f95224252b05bde00ca4f77a3"
    link=audit_link.audit(obj,linked,"author_cfg")
    report={"source_sha256":sha(raw),"core_sha256":core.sha256,"source_functions":len(d["functions"]),"source_blocks":sum(len(f["blocks"]) for f in d["functions"]),"source_ops":sum(len(b["ops"]) for f in d["functions"] for b in f["blocks"]),"target_object_compiler_used":False,"actual_object_bytes":len(obj),"actual_DSO_bytes":(o/"lowerer.so").stat().st_size,"link":link,"source_profile":"HCFG6401 explicit native canonical JSON representation"}
    (o/"build.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
