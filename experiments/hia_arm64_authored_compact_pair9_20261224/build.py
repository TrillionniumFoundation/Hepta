"""Independent pinned compact pair9 native helper object/closed DSO build."""
import argparse,builtins,hashlib,json,os,shutil,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from author import document
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct,compile_program_aarch64_direct
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
from experiments.hia_arm64_host_scalar_codegen_20261224 import audit_link
sha=lambda b:hashlib.sha256(b).hexdigest();SOURCE='734008f5a484c6852da3c451dce4676b04611867479d7f55305d1fc9dae0f179';CORE='bc98d65492b98b31249c54b4c148b0878d00a55c85eb53e0ffefc04a6408318c';OBJECT='59a16429d16254aacd5bd1a93e89f8fd1f85006131c506685aacea7c18446ad3';INVENTORY=(31,204,22);COUNTS=(22,294,1155)
def main():
    p=argparse.ArgumentParser();p.add_argument('--tool-root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();o=a.out.resolve();root=a.tool_root.resolve();assert not o.exists() and shutil.disk_usage(o.parent).free>=int(3.5*(1<<30))
    raw=(HERE/'arm64_compact_pair9.hepta').read_bytes();c=assemble_program(raw);d=c.as_dict();assert raw==render_assembly(document()).encode() and sha(raw)==SOURCE and c.sha256==CORE and (len(d['functions']),sum(len(f['blocks']) for f in d['functions']),sum(len(b['ops']) for f in d['functions'] for b in f['blocks']))==COUNTS
    orig_import=builtins.__import__;orig_popen=subprocess.Popen
    def restrict(n,*args,**kwargs):
        if any(x in n for x in ('llvm','hia_program_native','hia_machine_x64')):raise AssertionError('unselected backend '+n)
        return orig_import(n,*args,**kwargs)
    def no_process(*args,**kwargs):raise AssertionError('external object producer launched')
    try:
        builtins.__import__=restrict;subprocess.Popen=no_process
        x=emit_program_aarch64_direct(c,foreign_buffer_exports=(('f0',1<<20),));y=emit_program_aarch64_direct(c,foreign_buffer_exports=(('f0',1<<20),));assert x.object_bytes==y.object_bytes and x.text_bytes==y.text_bytes and len(x.object_bytes)==180744 and sha(x.object_bytes)==OBJECT
        e=Elf(x.object_bytes,1);r=e.relocs('.rela.text',e.symbols);assert all(v[0]==283 and v[2]==0 and (v[1] in e.defs or v[1]=='abort') for v in r.values()) and (len(e.defs),sum(v[1] in e.defs for v in r.values()),sum(v[1]=='abort' for v in r.values()))==INVENTORY
        o.mkdir();(o/'canonical.core').write_bytes(c.canonical_bytes);compile_program_aarch64_direct(x,program=c,output=o/'lowerer.o')
    finally:builtins.__import__=orig_import;subprocess.Popen=orig_popen
    b=(o/'lowerer.o').read_bytes();assert b==x.object_bytes and sha(b)==OBJECT
    ld=root/'usr/bin/aarch64-linux-gnu-ld';lib=root/'usr/aarch64-linux-gnu/lib/libc.so.6';assert sha(ld.read_bytes())=='bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a' and sha(lib.read_bytes())=='ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac'
    vers=o/'exports.map';vers.write_text('{ global: f0; local: *; };\n');env=dict(os.environ,LD_LIBRARY_PATH=str(root/'usr/lib/x86_64-linux-gnu'))
    for n in ('lowerer.so','repeat.so'):
        z=subprocess.run([str(ld),'-shared','-z','defs','-z','noexecstack','-z','relro','-z','now','--version-script',str(vers),'-soname','lowerer.so','-rpath-link',str(lib.parent),str(o/'lowerer.o'),str(lib),'-o',str(o/n)],capture_output=True,env=env,timeout=45);(o/(n+'.stdout')).write_bytes(z.stdout);(o/(n+'.stderr')).write_bytes(z.stderr);assert z.returncode==0 and not z.stdout and not z.stderr
    linked=(o/'lowerer.so').read_bytes();assert linked==(o/'repeat.so').read_bytes() and sha(linked)=='dc61a429345f051bb26d72e3f1a72a7ee4d5b53065607dea69870c14706af675';audit_link.INVENTORIES['author_cfg']=INVENTORY;link=audit_link.audit(b,linked,'author_cfg');r={'source_sha256':SOURCE,'core_sha256':CORE,'actual_object_sha256':OBJECT,'actual_object_bytes':len(b),'actual_DSO_sha256':sha(linked),'actual_DSO_bytes':len(linked),'actual_duplicate_object_and_link_bytes_equal':True,'source_functions':COUNTS[0],'source_blocks':COUNTS[1],'source_ops':COUNTS[2],'actual_independent_link_audit':link,'actual_target_execution':False};(o/'build.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n');print(json.dumps(r,sort_keys=True))
if __name__=='__main__':main()
