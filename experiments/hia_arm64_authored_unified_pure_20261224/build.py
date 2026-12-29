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
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--tool-root",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--role",choices=("packet","lowerer"),required=True);a=p.parse_args();o=a.out.resolve();root=a.tool_root.resolve();assert not o.exists() and shutil.disk_usage(o.parent).free>=int(3.5*(1<<30))
    identity={"packet":("arm64_unified_packet.hepta","e96e0fc1a330133f20ab11af4fe23988a3d3bcd15599c4930b0d4f5e83673362","f9b1955940abbf6c6d49104cf4e26e835d11cfce77f21c4770532489d1187403"),"lowerer":("arm64_unified_pure.hepta","d2e9e0e30fb381c3bec6142977990fb882f7caf4e44af8ace3d108318d366df7","9bb037b88ccfba45771e02d06c7db5673276eeb12113d525d3b4e0b897a334e0")}[a.role]
    raw=(HERE/identity[0]).read_bytes();core=assemble_program(raw);d=core.as_dict()
    assert sha(raw)==identity[1] and core.sha256==identity[2]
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
    obj=(o/"lowerer.o").read_bytes();assert obj==image.object_bytes and sha(obj)=={"packet":"9387e1c74e174ce20d2afacf4f465e258c423575600bce1458de73d5c0172f41","lowerer":"5b34cadb4c0dfaa132e257abd6f10c932b8b7fe39f996fee599972d572116eba"}[a.role]
    cross=root/"usr/aarch64-linux-gnu";lib=cross/"lib/libc.so.6";ld=root/"usr/bin/aarch64-linux-gnu-ld"
    assert sha(ld.read_bytes())=="bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a" and sha(lib.read_bytes())=="ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac"
    (o/"exports.map").write_text("{ global: f0; local: *; };\n")
    env=dict(os.environ,LD_LIBRARY_PATH=str(root/"usr/lib/x86_64-linux-gnu"))
    z=subprocess.run([str(ld),"-shared","-z","defs","-z","noexecstack","-z","relro","-z","now","--version-script",str(o/"exports.map"),"-soname","lowerer.so","-rpath-link",str(lib.parent),str(o/"lowerer.o"),str(lib),"-o",str(o/"lowerer.so")],capture_output=True,env=env,timeout=45)
    (o/"link.stdout").write_bytes(z.stdout);(o/"link.stderr").write_bytes(z.stderr);assert z.returncode==0 and not z.stdout and not z.stderr
    parsed=Elf(obj,1);rel=parsed.relocs(".rela.text",parsed.symbols);spans=len(parsed.defs);inside=sum(v[1] in parsed.defs for v in rel.values());outside=len(rel)-inside
    # Reuse unchanged exact structural audit. Inventory counts are separately
    # reviewed against the complete immutable authored object and reported.
    assert (spans,inside,outside)=={"packet":(48,510,46),"lowerer":(27,160,19)}[a.role]
    audit_link.INVENTORIES["author_cfg"]=(spans,inside,outside)
    linked=(o/"lowerer.so").read_bytes();assert sha(linked)=={"packet":"6720508ef0a81e12739a46c36a519ce012817976b12f4da519efa4c814967296","lowerer":"630e341cea03e6ef353003e2da9516ad511ceb33bfb91e915a31d5ab2dc10c7d"}[a.role]
    link=audit_link.audit(obj,linked,"author_cfg")
    report={"source_sha256":sha(raw),"core_sha256":core.sha256,"source_functions":len(d["functions"]),"source_blocks":sum(len(f["blocks"]) for f in d["functions"]),"source_ops":sum(len(b["ops"]) for f in d["functions"] for b in f["blocks"]),"target_object_compiler_used":False,"actual_object_bytes":len(obj),"actual_DSO_bytes":(o/"lowerer.so").stat().st_size,"link":link,"source_profile":"HCFG6405 explicit unified pure source/machine profile","role":a.role}
    (o/"build.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
