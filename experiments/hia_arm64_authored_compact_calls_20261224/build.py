"""Independent exact compact-call source object and duplicate closed native DSO link."""
import argparse,builtins,hashlib,json,os,shutil,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from author import document
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct,compile_program_aarch64_direct
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
from experiments.hia_arm64_host_scalar_codegen_20261224 import audit_link
sha=lambda b:hashlib.sha256(b).hexdigest()
SOURCE='b5b6afc3e1e67b52e0fa28fbbabcab1b4339c1ca2d537f6539f03f80d5dc9b04';CORE='6a01de798000201f834a8229034ecd060b4f244060563c7719154b57874e5922';OBJECT='1e0894995254e83c109bc878ce87bd3ad97a4ecb4d3d90048ca4883f9b89a874';INVENTORY=(29,129,21);COUNTS=(21,231,785)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tool-root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();root=a.tool_root.resolve();assert not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30))
    raw=(HERE/'arm64_compact_calls.hepta').read_bytes();core=assemble_program(raw);d=core.as_dict();assert raw==render_assembly(document()).encode() and sha(raw)==SOURCE and core.sha256==CORE and (len(d['functions']),sum(len(f['blocks']) for f in d['functions']),sum(len(b['ops']) for f in d['functions'] for b in f['blocks']))==COUNTS
    original_import=builtins.__import__;original_popen=subprocess.Popen
    def restricted_import(name,*args,**kwargs):
        if any(i in name for i in ('llvm','hia_program_native','hia_machine_x64')):raise AssertionError('unselected backend '+name)
        return original_import(name,*args,**kwargs)
    def no_process(*args,**kwargs):raise AssertionError('external object producer launched')
    try:
        builtins.__import__=restricted_import;subprocess.Popen=no_process
        x=emit_program_aarch64_direct(core,foreign_buffer_exports=(('f0',1<<20),));y=emit_program_aarch64_direct(core,foreign_buffer_exports=(('f0',1<<20),));assert x.object_bytes==y.object_bytes and x.text_bytes==y.text_bytes and len(x.object_bytes)==138408 and sha(x.object_bytes)==OBJECT
        obj=Elf(x.object_bytes,1);rel=obj.relocs('.rela.text',obj.symbols);assert all(v[0]==283 and v[2]==0 and (v[1] in obj.defs or v[1]=='abort') for v in rel.values());assert (len(obj.defs),sum(v[1] in obj.defs for v in rel.values()),sum(v[1]=='abort' for v in rel.values()))==INVENTORY
        out.mkdir();(out/'canonical.core').write_bytes(core.canonical_bytes);compile_program_aarch64_direct(x,program=core,output=out/'lowerer.o')
    finally:builtins.__import__=original_import;subprocess.Popen=original_popen
    object_bytes=(out/'lowerer.o').read_bytes();assert object_bytes==x.object_bytes and sha(object_bytes)==OBJECT
    ld=root/'usr/bin/aarch64-linux-gnu-ld';lib=root/'usr/aarch64-linux-gnu/lib/libc.so.6';assert sha(ld.read_bytes())=='bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a' and sha(lib.read_bytes())=='ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac'
    vers=out/'exports.map';vers.write_text('{ global: f0; local: *; };\n');env=dict(os.environ,LD_LIBRARY_PATH=str(root/'usr/lib/x86_64-linux-gnu'))
    for name in ('lowerer.so','repeat.so'):
        r=subprocess.run([str(ld),'-shared','-z','defs','-z','noexecstack','-z','relro','-z','now','--version-script',str(vers),'-soname','lowerer.so','-rpath-link',str(lib.parent),str(out/'lowerer.o'),str(lib),'-o',str(out/name)],capture_output=True,env=env,timeout=45);(out/(name+'.stdout')).write_bytes(r.stdout);(out/(name+'.stderr')).write_bytes(r.stderr);assert r.returncode==0 and not r.stdout and not r.stderr
    linked=(out/'lowerer.so').read_bytes();assert linked==(out/'repeat.so').read_bytes() and sha(linked)=='89bcb357157a5c2e33d1d29adaa9fb8a1cae748ac51d74f345d0c735f3b85702';audit_link.INVENTORIES['author_cfg']=INVENTORY;obs=audit_link.audit(object_bytes,linked,'author_cfg')
    report={'source_sha256':SOURCE,'core_sha256':CORE,'object_sha256':OBJECT,'source_functions':COUNTS[0],'source_blocks':COUNTS[1],'source_ops':COUNTS[2],'actual_object_bytes':len(object_bytes),'actual_DSO_bytes':len(linked),'actual_DSO_sha256':sha(linked),'actual_duplicate_objects_equal':True,'actual_duplicate_links_equal':True,'actual_independent_link_audit':obs,'actual_target_execution':False,'target_object_compiler_used':False};(out/'build.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps(report,sort_keys=True))
if __name__=='__main__':main()
