"""Independent new experimental helper build. No existing profile or source is modified."""
from pathlib import Path
import argparse,builtins,hashlib,json,os,shutil,subprocess,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct,compile_program_aarch64_direct
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
from experiments.hia_arm64_host_scalar_codegen_20261224 import audit_link
from author import document as machine_document
from packet_author import document as packet_document
sha=lambda b:hashlib.sha256(b).hexdigest()
PINS={
 'lowerer':('arm64_guarded_cfg.hepta','40e957a4a7c01bb642b6442dfc9ab68396daffab5c469a291fe728c7368b6e7c','f8f016072769e76f469d8324a24888b6da704e68e4cec097b2543e219dc1b01e','5e34bec351594d3d8dfad725ff548f7de87fb02b92a56df34e9e7c64be1b41ea',249816,(22,211,16),(16,349,1240)),
 'packet':('arm64_guarded_packet.hepta','8dcb118603b4bef1b2a69320059a10a7ea255e85ed18d365da950c8ea64894d7','d439b343418328999f380acf6d811611f16830b0546513dadaebe18f9d44850a','4175f5ba69031a3fdd94ec45411fee8382a5aa7af983c64d0c76ad991c2d38ec',460040,(45,539,43),(43,896,3392)),
}
DSO_PINS={"packet":"228014bd9990a62f724da49f87760f53e8216cec7a4579051b696684152e1e2b","lowerer":"7bb986e6519e2d29d40139f9ca92a6ddfe45b86b474433037dfea586c10f3de7"}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tool-root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--role',choices=tuple(PINS),required=True);a=p.parse_args();root=a.tool_root.resolve();out=a.out.resolve();assert not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30));name,source_hash,core_hash,object_hash,object_size,inventory,counts=PINS[a.role]
    raw=(HERE/name).read_bytes();p=assemble_program(raw);d=p.as_dict();assert sha(raw)==source_hash and p.sha256==core_hash and raw==render_assembly(machine_document() if a.role=='lowerer' else packet_document()).encode() and (len(d['functions']),sum(len(f['blocks']) for f in d['functions']),sum(len(b['ops']) for f in d['functions'] for b in f['blocks']))==counts
    # Existing direct machine owner must not import other backends or launch
    # external object producers. Every original pinned file remains unchanged.
    def guarded_import(name,*args,**kwargs):
        if any(x in name for x in ('llvm','hia_program_native','hia_machine_x64')):raise AssertionError('unselected backend '+name)
        return original_import(name,*args,**kwargs)
    def no_process(*args,**kwargs):raise AssertionError('external object producer launched')
    original_import=builtins.__import__;original_popen=subprocess.Popen
    try:
        builtins.__import__=guarded_import;subprocess.Popen=no_process
        img=emit_program_aarch64_direct(p,foreign_buffer_exports=(('f0',1<<20),));repeat=emit_program_aarch64_direct(p,foreign_buffer_exports=(('f0',1<<20),));assert img.object_bytes==repeat.object_bytes and img.text_bytes==repeat.text_bytes and sha(img.object_bytes)==object_hash and len(img.object_bytes)==object_size
        obj=Elf(img.object_bytes,1);rel=obj.relocs('.rela.text',obj.symbols);assert all(v[0]==283 and v[2]==0 and (v[1] in obj.defs or v[1]=='abort') for v in rel.values());assert (len(obj.defs),sum(v[1] in obj.defs for v in rel.values()),sum(v[1]=='abort' for v in rel.values()))==inventory
        out.mkdir();(out/'canonical.core').write_bytes(p.canonical_bytes);compile_program_aarch64_direct(img,program=p,output=out/'lowerer.o')
    finally:builtins.__import__=original_import;subprocess.Popen=original_popen
    actual=(out/'lowerer.o').read_bytes();assert actual==img.object_bytes and sha(actual)==object_hash
    ld=root/'usr/bin/aarch64-linux-gnu-ld';lib=root/'usr/aarch64-linux-gnu/lib/libc.so.6';assert sha(ld.read_bytes())=='bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a' and sha(lib.read_bytes())=='ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac'
    vers=out/'exports.map';vers.write_text('{ global: f0; local: *; };\n');env=dict(os.environ,LD_LIBRARY_PATH=str(root/'usr/lib/x86_64-linux-gnu'))
    # Both actual independent links of exact same immutable object must be
    # byte-identical. Prior audit inventories and all original assertions
    # remain intact; new role has its own independently measured exact pins.
    for target in ('lowerer.so','repeat.so'):
        z=subprocess.run([str(ld),'-shared','-z','defs','-z','noexecstack','-z','relro','-z','now','--version-script',str(vers),'-soname','lowerer.so','-rpath-link',str(lib.parent),str(out/'lowerer.o'),str(lib),'-o',str(out/target)],capture_output=True,env=env,timeout=45);(out/(target+'.stdout')).write_bytes(z.stdout);(out/(target+'.stderr')).write_bytes(z.stderr);assert z.returncode==0 and not z.stdout and not z.stderr
    linked=(out/'lowerer.so').read_bytes();assert linked==(out/'repeat.so').read_bytes() and sha(linked)==DSO_PINS[a.role] and sha((out/'lowerer.o').read_bytes())==object_hash
    previous=dict(audit_link.INVENTORIES);role='exact_HCFG6409_'+a.role;assert role not in previous
    try:
        audit_link.INVENTORIES[role]=inventory;assert all(audit_link.INVENTORIES[k]==v for k,v in previous.items());report=audit_link.audit(actual,linked,role);assert report==audit_link.audit(actual,(out/'repeat.so').read_bytes(),role)
    finally:del audit_link.INVENTORIES[role];assert audit_link.INVENTORIES==previous
    receipt={'source_sha256':source_hash,'core_sha256':core_hash,'source_functions':counts[0],'source_blocks':counts[1],'source_ops':counts[2],'actual_object_bytes':object_size,'actual_DSO_bytes':len(linked),'actual_repeat_object_equal':True,'actual_repeat_DSO_equal':True,'independent_full_link_audit':report,'target_object_compiler_used':False,'source_profile':'HCFG6409 explicit guarded unsigned checked arithmetic','role':a.role,'actual_target_execution':False};(out/'build.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n');print(json.dumps(receipt,sort_keys=True))
if __name__=='__main__':main()
