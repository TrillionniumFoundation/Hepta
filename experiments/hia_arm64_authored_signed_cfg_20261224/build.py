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
    from author import document as lowerer
    from packet_author import document as packet
    from hepta.hia_agent_assembly import render_assembly
    raw=(HERE/('arm64_signed_packet.hepta' if a.role=='packet' else 'arm64_signed_cfg.hepta')).read_bytes();core=assemble_program(raw);d=core.as_dict();assert raw==render_assembly(packet() if a.role=='packet' else lowerer()).encode()
    pins={'lowerer': ('41ade77e7f18221f12089bd802a7f1872cd16fb563558991980093e8bac39c78', '647a1a8811c43a4d776c3b7b9e1129a45051b1efab0ddee5af782fd356e44253', 'fb46b423112c1268e4db372a5030ee7c8090923bac714e78d2b90463532c9b78', 'f95154a39c02b7654215047a8b8b8087a127b7b92579774713b0171406f5f4ea', 21, 117, 15), 'packet': ('0486e630c0293a265738b7312d9be5afbcd5bcdac6e0fa0970821668e5eb0d9e', 'a788a18adb4c21f37f5b105a2c13c9bb43de280f624407b0104b34f181f0de76', 'db8853c653711cfd2b814f66808d8e880bb4bf981c8c75e00659751c837ae281', '87bc6d1efecf3f4e5a429ede9720e45832f6ea1140204858199fd31c4b3d70be', 44, 465, 42)}
    identity=pins[a.role];assert (sha(raw),core.sha256)==identity[:2]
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
    obj=(o/"lowerer.o").read_bytes();assert obj==image.object_bytes and sha(obj)==identity[2]
    cross=root/"usr/aarch64-linux-gnu";lib=cross/"lib/libc.so.6";ld=root/"usr/bin/aarch64-linux-gnu-ld"
    assert sha(ld.read_bytes())=="bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a" and sha(lib.read_bytes())=="ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac"
    (o/"exports.map").write_text("{ global: f0; local: *; };\n")
    env=dict(os.environ,LD_LIBRARY_PATH=str(root/"usr/lib/x86_64-linux-gnu"))
    z=subprocess.run([str(ld),"-shared","-z","defs","-z","noexecstack","-z","relro","-z","now","--version-script",str(o/"exports.map"),"-soname","lowerer.so","-rpath-link",str(lib.parent),str(o/"lowerer.o"),str(lib),"-o",str(o/"lowerer.so")],capture_output=True,env=env,timeout=45)
    (o/"link.stdout").write_bytes(z.stdout);(o/"link.stderr").write_bytes(z.stderr);assert z.returncode==0 and not z.stdout and not z.stderr
    parsed=Elf(obj,1);rel=parsed.relocs(".rela.text",parsed.symbols);spans=len(parsed.defs);inside=sum(v[1] in parsed.defs for v in rel.values());outside=len(rel)-inside
    # Reuse unchanged exact structural audit. Inventory counts are separately
    # reviewed against the complete immutable authored object and reported.
    assert (spans,inside,outside)==identity[4:]
    audit_link.INVENTORIES["author_cfg"]=(spans,inside,outside)
    linked=(o/"lowerer.so").read_bytes();assert sha(linked)==identity[3]
    link=audit_link.audit(obj,linked,"author_cfg")
    report={"source_sha256":sha(raw),"core_sha256":core.sha256,"source_functions":len(d["functions"]),"source_blocks":sum(len(f["blocks"]) for f in d["functions"]),"source_ops":sum(len(b["ops"]) for f in d["functions"] for b in f["blocks"]),"target_object_compiler_used":False,"actual_object_bytes":len(obj),"actual_DSO_bytes":(o/"lowerer.so").stat().st_size,"link":link,"source_profile":"HCFG6407 explicit signed/unsigned mixed CFG native source and machine profile","role":a.role}
    (o/"build.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
