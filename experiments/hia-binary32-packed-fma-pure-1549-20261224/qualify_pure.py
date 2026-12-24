#!/usr/bin/env python3
import argparse,ast,gzip,hashlib,importlib.util,json,os,resource,selectors,struct,subprocess,sys,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from oracle import pair_rows,packed,oracle,separate,S,INF,MASK
from prove_source import pin,require
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04';MUL='e35eddd4fd8b995a3e5c1215ae3a1ad88db4ec0c';MP='experiments/hia-binary64-mul-bits-1549-20261224/'
def wire(v):return (json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def git(r,*a):return subprocess.check_output(['git','-C',str(r),*a])
def run(a,**kw):
 r=subprocess.run(list(map(str,a)),capture_output=True,timeout=90,**kw);require(r.returncode==0,'command failed '+r.stderr.decode(errors='replace')[-1200:]);return r.stdout
def load(core,ref,path,dest,name):
 b=git(core,'show',ref+':'+path);dest.write_bytes(b);sp=importlib.util.spec_from_file_location(name,dest);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
def main():
 p=argparse.ArgumentParser()
 for k in ('hepta','rustc','toolcache','output'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();core=a.hepta.resolve();out=a.output.absolute();require(not out.exists() and not out.is_relative_to(core),'fresh output');require(git(core,'rev-parse','HEAD').decode().strip()==CORE and git(core,'rev-parse','HEAD^{tree}').decode().strip()==TREE and not git(core,'status','--short'),'exact stock source');out.mkdir(mode=0o700);sys.path.insert(0,str(core))
 from hepta.hia_agent_assembly import assemble_program
 from hepta.hia_program_runtime import execute_program
 from hepta.hia_program_native import emit_program_machine,compile_program_machine
 from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
 from tools.check_hia_agent_schema_sources import _require_source_scope
 _require_source_scope();src=(HERE/'binary32_packed_fma.hepta').read_bytes();checked=assemble_program(src);proofraw=gzip.decompress((HERE/'ACTUAL_SOURCE_PROOFS.json.gz').read_bytes());proof=json.loads(proofraw);require(proof['source']==pin(src) and proof['verified_core']==pin(checked.canonical_bytes) and len(proof['actual_UNSAT_queries'])==25 and all(q['actual']=='unsat' for q in proof['actual_UNSAT_queries']),'actual source proof')
 # Independent exact rational/Rust/C++ whole corpus.
 groups,step,vals=pair_rows();wanted=[packed(*v) for v in vals];inp=b''.join(struct.pack('<3Q',*v) for v in vals);expected=b''.join(struct.pack('<Q',v) for v in wanted);fixture=out/'fma32.bin';packed_rows=b''.join(struct.pack('<4Q',*v,w) for v,w in zip(vals,wanted));fixture.write_bytes(b'HIA32FMA'+struct.pack('<Q',len(vals))+packed_rows)
 rbin=out/'rust_reference';cbin=out/'cxx_reference';run([a.rustc.resolve(),'--edition=2024','-C','opt-level=2',HERE/'reference.rs','-o',rbin]);run(['g++','-std=c++20','-O2','-fno-fast-math','-ffp-contract=off',HERE/'reference.cpp','-o',cbin]);rust=run([rbin],input=inp);cxx=run([cbin],input=inp);require(rust==cxx==expected,'independent fused Rust/C++ rational comparison')
 scalar=[v for _,g in groups for v in g];different=[i for i,v in enumerate(scalar) if separate(*v)!=oracle(*v)];require(different,'actual fused differs separately rounded')
 print('REFERENCE PASS',len(vals),'scalar rows different fused vs separate',len(different),flush=True)
 probes=vals[::max(1,len(vals)//500)]+vals[:16]+vals[-16:];vm=[]
 for row in probes:
  ac=execute_program(checked,'packed_binary32_fma',list(row));require(ac['status']=='returned' and ac['result']==packed(*row),'VM exact FMA differs');vm.append((*row,ac['result']))
 mutants=[]
 for n,old,new,inp3 in [
 ('directional_fraction_floor',b'adjust:u64 = select(lost,one,zero)',b'adjust:u64 = select(lost,zero,zero)',(0x3f800001,0x3fc00000,S|1)),
 ('lost_final_jam',b'jam:u64 = select(fs,one_f,zero_f)',b'jam:u64 = select(fs,zero_f,zero_f)',(0x3f800003,0x3fc00000,1)),
 ('special_invalid_nan',b'nan:u64 = const() {"value":2143289344}',b'nan:u64 = const() {"value":2139095040}',(INF,0,0)),
 ('exact_zero_sign',b'zero_sign:u64 = select(same_sign,zs,zero_v)',b'zero_sign:u64 = select(same_sign,zero_v,zero_v)',(S,0x3f800000,S)),
 ('wrong_upper_lane_input',b'a1:u64 = int.shr.checked(a,shift)',b'a1:u64 = bit.and(a,mask)',((0x40000000<<32)|0x3f800000,(0x3f800000<<32)|0x3f800000,0))]:
  require(src.count(old)==1,'source mutant seam');mut=assemble_program(src.replace(old,new,1));v=execute_program(mut,'packed_binary32_fma',list(inp3))['result'];w=packed(*inp3);require(v!=w,'mutant control did not detect '+n+' '+hex(v));mutants.append({'name':n,'args':inp3,'actual_mutant':v,'independent_oracle':w,'mutant_Core':pin(mut.canonical_bytes),'native_executed':False})
 print('VM PASS',len(vm),'mutants',len(mutants),flush=True)
 im=emit_program_machine(checked);obj=out/'binary32_packed_fma.x86_64.o';so=out/'binary32_packed_fma.x86_64.so';log=[];rr=compile_program_machine(im,program=checked,output=obj,kind='object',linker='/missing/no-linker',command_log=log,timeout_seconds=20);require(not log and obj.read_bytes()==im.object_bytes and rr['claims']['direct_machine_code'] and not rr['claims']['assembler_used'],'direct object');compile_program_machine(im,program=checked,output=so,kind='shared',linker='ld',command_log=[],timeout_seconds=20)
 eb=load(core,MUL,MP+'qualify_mul.py',out/'previous_x64_binder.py','previous_x64');eb.EXPORTS=('packed_binary32_fma',);bind=eb.bind_linked_text(obj.read_bytes(),so.read_bytes());er,en,ed,est=eb.elf(so.read_bytes(),62,3);t=er[en.index('.text')];anchor=next(v for v in eb.symbol_table(er,en,ed,est,'.dynsym') if v['name']=='packed_binary32_fma')
 xneg=[]
 for off in [t[4],t[4]+bind['original_relocations'][0]['object_text_offset']]:
  bad=bytearray(so.read_bytes());bad[off]^=1
  try:eb.bind_linked_text(obj.read_bytes(),bytes(bad))
  except ValueError as e:xneg.append(str(e))
  else:raise ValueError('x64 mutant bound')
 exe=out/'observer_x64';run(['gcc','-O2','-Wall','-Wextra','-Werror',HERE/'observer_pure.c','-ldl','-o',exe]);xstdout=run([exe,so,fixture,t[4],t[5],anchor['value']-t[3]]).decode();require(xstdout.startswith(f'PASS rows {len(vals)} '),'actual x64 exact rows');print('X64',xstdout.strip(),flush=True)
 arm=emit_program_aarch64_direct(checked);ao=out/'binary32_packed_fma.aarch64.o';ao.write_bytes(arm.object_bytes)
 old=git(core,'show',MUL+':'+MP+'qualify_a64.py');mo=load(core,MUL,MP+'qualify_a64.py',out/'previous_a64_binder.py','previous_a64');node=next(n for n in ast.parse(old).body if isinstance(n,ast.FunctionDef) and n.name=='bind');notes={'count':0}
 class Change(ast.NodeTransformer):
  def visit_Constant(self,node):
   if node.value=='binary64_mul_bits':notes['count']+=1;return ast.copy_location(ast.Constant('packed_binary32_fma'),node)
   return node
 node=Change().visit(node);require(notes['count']==1,'exact previous binder anchor only');ns={'ELF':mo.ELF,'pin':pin,'require':require,'struct':struct};exec(compile(ast.Module(body=[node],type_ignores=[]),'prior_binder_anchor_only','exec'),ns)
 root=a.toolcache.resolve()/'root';usr=root/'usr';cross=usr/'aarch64-linux-gnu';lib=cross/'lib';gcc=usr/'bin/aarch64-linux-gnu-gcc-14';qemu=usr/'bin/qemu-aarch64';pins={gcc:'fb743ca27a77466c91da66047eec879a615993feaabd860aaf3750e7b222b131',usr/'bin/aarch64-linux-gnu-ld.bfd':'bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a',lib/'libc.a':'804402064b0766d3e379796ab1539081267fab63673f3585c21427a67867c812',usr/'lib/gcc-cross/aarch64-linux-gnu/14/libgcc.a':'60dbf748e1c310aa50300a33f30bf4ee070061071aee74a52cf115a7b8765e50',qemu:'73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943'}
 require(all(pin(p.read_bytes())['sha256']==h for p,h in pins.items()),'official toolchain pin')
 packages=json.loads((a.toolcache.resolve()/'package-identities.json').read_bytes())
 for k,v in packages.items():
  f=a.toolcache.resolve()/'downloads'/Path(v['Filename']).name;require(f.stat().st_size==int(v['Size']) and pin(f.read_bytes())['sha256']==v['SHA256'],'package payload')
 ae=out/'observer_a64';run([gcc,'--sysroot='+str(root),'-B',str(cross/'bin')+'/','-B',str(usr/'lib/gcc-cross/aarch64-linux-gnu/14')+'/','-isystem',cross/'include','-L',lib,'-O2','-static','-Wall','-Wextra','-Werror','-Wl,-z,noexecstack,--no-relax',HERE/'observer_pure.c',ao,'-o',ae],env=dict(os.environ,LD_LIBRARY_PATH=str(usr/'lib/x86_64-linux-gnu')))
 eraw=ae.read_bytes();ab=ns['bind'](ao.read_bytes(),eraw,pin(ao.read_bytes())['sha256']);aneg=[]
 for off in [ab['linked_text_file_offset'],ab['linked_text_file_offset']+ab['original_CALL26_records'][0]['offset']]:
  bad=bytearray(eraw);bad[off]^=1
  try:ns['bind'](ao.read_bytes(),bytes(bad),pin(ao.read_bytes())['sha256'])
  except ValueError as e:aneg.append(str(e))
  else:raise ValueError('A64 mutant bound')
 caps=[(resource.RLIMIT_CPU,30,'Max cpu time'),(resource.RLIMIT_AS,256<<20,'Max address space'),(resource.RLIMIT_STACK,8<<20,'Max stack size'),(resource.RLIMIT_FSIZE,16<<20,'Max file size'),(resource.RLIMIT_NOFILE,32,'Max open files'),(resource.RLIMIT_CORE,0,'Max core file size')]
 def setup():
  for k,n,_ in caps:resource.setrlimit(k,(n,n))
 cmd=[qemu,'-cpu','max',ae,fixture,str(ab['linked_text_file_offset']),str(ab['linked_text']['bytes']),str(ab['anchor_symbol_offset'])];proc=subprocess.Popen(list(map(str,cmd)),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={k:v for k,v in os.environ.items() if not k.startswith(('QEMU_','LD_'))},preexec_fn=setup)
 try:
  sel=selectors.DefaultSelector();sel.register(proc.stdout,selectors.EVENT_READ);require(sel.select(20),'guest readiness timeout');ready=proc.stdout.readline();require(ready==b'READY exact guest caps\n','guest caps');lim=Path(f'/proc/{proc.pid}/limits').read_text().splitlines();observed={}
  for _,n,k in caps:
   row=next(x for x in lim if x.startswith(k))[len(k):].split();require(row[0]==row[1]==str(n),'host exact caps');observed[k]=[n,n]
  stdout,stderr=proc.communicate(b'Y',timeout=60);require(proc.returncode==0 and not stderr,'guest failure '+stderr.decode(errors='replace')[-1000:])
 finally:
  if proc.poll() is None:proc.kill();proc.wait(timeout=5)
 astdout=stdout.decode();require(astdout.split()[:5]==xstdout.split()[:5],'actual A64 rows/FNV differ x64')
 assets=[obj,so,ao];zpath=out/'MACHINE_ARTIFACTS.zip'
 with zipfile.ZipFile(zpath,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as zz:
  for p in sorted(assets):
   zi=zipfile.ZipInfo(p.name,(2026,12,24,0,0,0));zi.external_attr=0o100644<<16;zz.writestr(zi,p.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 members={p.name:pin(p.read_bytes()) for p in assets}
 with zipfile.ZipFile(zpath) as zz:require({n:pin(zz.read(n)) for n in zz.namelist()}==members,'archive')
 typed={}
 for typ in ('u64','f32','f64','vec4f32'):
  try:v=assemble_program(f'hia-asm.v2 hepta.hia.program.v9 fp_probe\nexports(entry)\nfn entry(x:{typ}) -> ({typ}) effects() entry(start)\nblock start(*)\n  ret(x)\nend\n')
  except ValueError as e:require(typ!='u64' and 'E_HIA_TYPE' in str(e),'type gate');typed[typ]=str(e)
  else:require(typ=='u64','type gate');typed[typ]=v.sha256
 _require_source_scope();require(not git(core,'status','--short'),'stock source changed')
 result={'status':'ACTUAL_PURE_HIA_PACKED_BINARY32_FMA_X64_A64_PASS','scope':'Exact pure integer fused one-round two packed binary32 lanes on raw u64, canonical positive quiet NaN per lane, no typed/default/production; no FP flags or payload propagation.','exact_core':CORE,'exact_tree':TREE,'source':pin(src),'verified_core':pin(checked.canonical_bytes),'source_proof':pin(proofraw),'actual_source_obligations':25,'actual_mutant_controls':mutants,'actual_VM_rows':len(vm),'actual_VM_trace':pin(b''.join(struct.pack('<4Q',*r) for r in vm)),'actual_rows':len(vals),'actual_dataset_counts':{k:len(g) for k,g in groups},'actual_scalar_rows_each_lane':len(scalar),'actual_lane_permutation_step':step,'actual_cross_lane_controls':len(vals)-len(scalar),'actual_scalar_fused_distinct_from_separate':len(different),'fused_distinct_examples':[{'args':scalar[i],'fused':oracle(*scalar[i]),'separate':separate(*scalar[i])} for i in different[:16]],'actual_fixture':pin(fixture.read_bytes()),'actual_packed_rows':pin(packed_rows),'actual_Rust_reference':pin(rbin.read_bytes()),'actual_CXX_reference':pin(cbin.read_bytes()),'actual_reference_input':pin(inp),'actual_Rust_and_CXX_output':pin(expected),'actual_x64_stdout':xstdout,'actual_x64_binding':bind,'actual_x64_link_negatives':xneg,'actual_A64_stdout':(ready+stdout).decode(),'actual_A64_binding':ab,'actual_A64_link_negatives':aneg,'actual_A64_guest_caps':observed,'actual_toolchain_pins':{str(p.relative_to(root)):v for p,v in pins.items()},'original_typed_refusals':typed,'artifact_members':members,'archive':pin(zpath.read_bytes()),'physical_A64_execution':False,'whole_backend_proof':False,'production_or_owner_authority':False}
 raw=wire(result);require(not any(v in raw for v in (b'/workspace/',b'/home/',b'/tmp/')),'private path');(out/'PUBLIC_REPORT.json.gz').write_bytes(gzip.compress(raw,mtime=0));print('PASS report',pin(raw),astdout.strip(),flush=True)
if __name__=='__main__':main()
