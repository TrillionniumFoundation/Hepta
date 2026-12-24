"""Requalify exact #1708 object emission and prior independent logical corpus in capped A64 guest."""
import argparse,ast,gzip,hashlib,importlib.util,json,os,random,resource,selectors,shutil,struct,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE='d7b9c9e8b004b27dc5ad8162cdb083ad61ef8b0e';BASE_TREE='269e46df2c37151fb04099a90e81cfc7b0fdb389'
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04'
PRIOR={'numeric.py':'845619c40e0775539c2ac0e3957e2fbe1dc7b82e2e3665e4ca8fcd784b9b55b1','qualify.py':'0ddc771e94549838770b183bfbe93ed33acd3dc62a8759fb9de807480e31a468','actual/PUBLIC_REPORT.json.gz':'361fdec1a75b38589539ea3f00103b19b64b48016e055314813a180fe9773dbe'}
BINDER_REF='e35eddd4fd8b995a3e5c1215ae3a1ad88db4ec0c';BINDER_PATH='experiments/hia-binary64-mul-bits-1549-20261224/qualify_a64.py';BINDER_SHA='1904df0e10d767188cae0f3b852c4be80ce7d14afb7637460373fd0d81cfc009'
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(b):return {'bytes':len(b),'sha256':sha(b)}
def require(x,y):
 if not x:raise ValueError(y)
def git(r,*a):return subprocess.check_output(['git','-C',str(r),*a])
def run(a,**kw):
 r=subprocess.run(list(map(str,a)),capture_output=True,timeout=60,**kw);require(r.returncode==0 and not r.stderr,'command failed '+r.stderr.decode(errors='replace')[-1200:]);return r.stdout

def main():
 p=argparse.ArgumentParser()
 for n in ('hepta','prior','toolcache','output'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();core=a.hepta.resolve();prior=a.prior.resolve();cache=a.toolcache.resolve();out=a.output.resolve();require(not out.exists() and not out.is_relative_to(core) and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)),'fresh disk floor');require(git(core,'rev-parse','HEAD').decode().strip()==CORE and git(core,'rev-parse','HEAD^{tree}').decode().strip()==TREE and not git(core,'status','--short'),'exact clean stock');require(all(sha((prior/k).read_bytes())==v for k,v in PRIOR.items()),'immutable prior exact files');out.mkdir(mode=0o700)
 sys.path[:0]=[str(prior),str(core)];from numeric import TYPES,lower
 from qualify import fixtures,carrier,load_oracle
 from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
 from hepta.hia_agent_assembly import assemble_program
 from tools.check_hia_agent_schema_sources import _require_source_scope
 _require_source_scope();prraw=gzip.decompress((prior/'actual/PUBLIC_REPORT.json.gz').read_bytes());require(sha(prraw)=='aa8ace0059ecd1973e7637768c5aea0eafe44e1d5f303bfdee06995315cf48a5','exact prior actual report');pr=json.loads(prraw);oracle={w:load_oracle(core,w,out)[0] for w in (32,64)}
 # Original binder exact source; only anchor name changed, same relocation/function checks.
 br=git(core,'show',BINDER_REF+':'+BINDER_PATH);require(sha(br)==BINDER_SHA,'prior binder pin');bp=out/'previous_binder.py';bp.write_bytes(br);spec=importlib.util.spec_from_file_location('old_binder',bp);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);node=next(n for n in ast.parse(br).body if isinstance(n,ast.FunctionDef) and n.name=='bind');notes={'count':0}
 class Change(ast.NodeTransformer):
  def visit_Constant(self,n):
   if n.value=='binary64_mul_bits':notes['count']+=1;return ast.copy_location(ast.Constant('typed_entry0'),n)
   return n
 node=Change().visit(node);require(notes['count']==1,'exact anchor only');ns={'ELF':mod.ELF,'pin':pin,'require':require,'struct':struct};exec(compile(ast.Module(body=[node],type_ignores=[]),'anchor_only','exec'),ns)
 # Use exact stock historical ABI observer: add only six raw argument loads.
 abi=git(core,'show',CORE+':experiments/hia_arm64_binary64_leaf_20261224/android_fp_observer.S');old=b'    ldp x0, x1, [x9, #8]\n';added=b'    ldr x2, [x9, #176]\n    ldr x3, [x9, #184]\n    ldr x4, [x9, #192]\n    ldr x5, [x9, #200]\n';require(abi.count(old)==abi.count(b'.endmacro\n')==1 and abi.count(b'    blr x16\n')==1,'source adaptation seam');adapted=abi.replace(b'.endmacro\n',b'.endm\n',1).replace(old,old+added,1);require(adapted.replace(b'.endm\n',b'.endmacro\n',1).replace(added,b'',1)==abi,'exact inverse source');abis=out/'observer_abi.S';abis.write_bytes(adapted)
 root=cache/'root';usr=root/'usr';cross=usr/'aarch64-linux-gnu';lib=cross/'lib';gcc=usr/'bin/aarch64-linux-gnu-gcc-14';qemu=usr/'bin/qemu-aarch64';pins={gcc:'fb743ca27a77466c91da66047eec879a615993feaabd860aaf3750e7b222b131',usr/'bin/aarch64-linux-gnu-ld.bfd':'bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a',lib/'libc.a':'804402064b0766d3e379796ab1539081267fab63673f3585c21427a67867c812',usr/'lib/gcc-cross/aarch64-linux-gnu/14/libgcc.a':'60dbf748e1c310aa50300a33f30bf4ee070061071aee74a52cf115a7b8765e50',qemu:'73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943'};require(all(sha(p.read_bytes())==h for p,h in pins.items()),'original official toolchain pin');packages=json.loads((cache/'package-identities.json').read_bytes())
 for k,v in packages.items():
  f=cache/'downloads'/Path(v['Filename']).name;require(f.stat().st_size==int(v['Size']) and sha(f.read_bytes())==v['SHA256'],'package payload')
 caps=[(resource.RLIMIT_CPU,30,'Max cpu time'),(resource.RLIMIT_AS,256<<20,'Max address space'),(resource.RLIMIT_STACK,8<<20,'Max stack size'),(resource.RLIMIT_FSIZE,16<<20,'Max file size'),(resource.RLIMIT_NOFILE,32,'Max open files'),(resource.RLIMIT_CORE,0,'Max core file size')]
 def setup():
  for k,v,_ in caps:resource.setrlimit(k,(v,v))
 rng=random.Random(0x5459504544464d41);reports={}
 for label,typ,names,args,source in fixtures():
  require(shutil.disk_usage(out).free>=int(3.5*(1<<30)),'disk floor');before=pr['reports'][label];require(pr['fixtures'][label].encode()==source and before['source_sha256']==sha(source),'exact prior typed source');parsed,g,checked,meta=lower(core,source);require(meta==before['projection'],'exact prior source map and Core');im=emit_program_aarch64_direct(checked);obj=im.object_bytes;require(pin(obj)=={k:v for k,v in before['a64_object'].items() if k!='executed'} and before['a64_object']['executed'] is False,'exact earlier unexecuted object bytes');op=out/(label+'.o');op.write_bytes(obj);_,w,n=TYPES[typ];mod_oracle=oracle[w];words=len(names)*meta['words_per_argument'];results=len(meta['exports']);s=1<<(w-1);inf=0x7f800000 if w==32 else 0x7ff0000000000000;one=0x3f800000 if w==32 else 0x3ff0000000000000;edges=[0,s,1,s|1,one,one+1,one-1,inf-1,inf,s|inf,inf+1,inf|(1<<(22 if w==32 else 51))];inputs=[]
  if names:
   for i in range(512):inputs.append({p:tuple(edges[(i+j*5+k*7)%len(edges)] for k in range(n)) if i<128 else tuple(rng.getrandbits(w) for _ in range(n)) for j,p in enumerate(names)})
  else:inputs=[{}]
  trace=hashlib.sha256();rows=[];digest=14695981039346656037
  for values in inputs:
   v=[values[p] if isinstance(p,str) else p for p in args];want=carrier(typ,[mod_oracle.oracle(*(q[l] for q in v)) for l in range(n)]);flat=[q for p in names for q in carrier(typ,values[p])];trace.update(json.dumps([flat,want]).encode()+b'\n');row=flat+[0x13579bdf24680000+j for j in range(words,6)]+want+[0]*(2-results);rows.append(struct.pack('<8Q',*row))
   for x in row:digest=((digest^x)*1099511628211)&((1<<64)-1)
  require(trace.hexdigest()==before['trace_sha256'] and len(inputs)==before['actual_logical_rows'],'exact previous expected/reference trace');fixture=out/(label+'.bin');fixture.write_bytes(b'HIA1708A'+struct.pack('<4Q',len(inputs),words,results,int(typ=='f32'))+b''.join(rows));exe=out/(label+'.elf');run([gcc,'--sysroot='+str(root),'-B',str(cross/'bin')+'/','-B',str(usr/'lib/gcc-cross/aarch64-linux-gnu/14')+'/','-isystem',cross/'include','-L',lib,'-O2','-static','-Wall','-Wextra','-Werror','-Wl,-z,noexecstack,--no-relax',f'-DTWO={results-1}',HERE/'observer.c',abis,op,'-o',exe],env=dict(os.environ,LD_LIBRARY_PATH=str(usr/'lib/x86_64-linux-gnu')));eraw=exe.read_bytes();binding=ns['bind'](obj,eraw,sha(obj));other=mod.ELF(obj,1).defs['typed_entry1'][0] if results==2 else 0;neg=[]
  for label_bad,offset in [('wrong_nonrelocation_byte',binding['linked_text_file_offset']),('wrong_CALL26_target',binding['linked_text_file_offset']+binding['original_CALL26_records'][0]['offset'])]:
   bad=bytearray(eraw);bad[offset]^=1
   try:ns['bind'](obj,bytes(bad),sha(obj))
   except ValueError as e:neg.append({'case':label_bad,'refusal':str(e),'executed':False})
   else:raise ValueError('binder mutation accepted')
  cmd=[qemu,'-cpu','max',exe,fixture,binding['linked_text_file_offset'],binding['linked_text']['bytes'],binding['anchor_symbol_offset'],other];proc=subprocess.Popen(list(map(str,cmd)),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={k:v for k,v in os.environ.items() if not k.startswith(('QEMU_','LD_'))},preexec_fn=setup)
  try:
   sel=selectors.DefaultSelector();sel.register(proc.stdout,selectors.EVENT_READ);require(sel.select(20),'guest readiness timeout');ready=proc.stdout.readline();require(ready==b'READY exact guest caps\n','guest cap handshake');host=Path(f'/proc/{proc.pid}/limits').read_text().splitlines();observed={}
   for _,v,k in caps:
    row=next(x for x in host if x.startswith(k))[len(k):].split();require(row[0]==row[1]==str(v),'host cap');observed[k]=[v,v]
   stdout,stderr=proc.communicate(b'Y',timeout=60);require(proc.returncode==0 and not stderr,'A64 guest failure '+stderr.decode(errors='replace')[-1000:]);lines=stdout.decode().splitlines();samples=sum(i<16 or i%128==0 for i in range(len(inputs)));dirty=min(16,len(inputs)) if typ=='f32' and words else 0;base=len(inputs)*results;extra=samples*results*7;require(lines[-1]==f'PASS rows {len(inputs)} results {results} dirty {dirty} FNV {digest:016x} ABI_X0_X30_SP_X18_X19_X29_D8_D15_FPCR_FPSR','guest full row receipt');modes=[]
   for m,line in enumerate(lines[:-1]):
    f=line.split();require(f[:2]==['MODE',str(m)] and len(f)==5 and int(f[2])==(base+dirty if m==0 else samples*results),'exact mode call receipt');modes.append({'index':m,'calls':int(f[2]),'observed_fpcr':f[3],'observed_fpsr':f[4]})
   require(len(modes)==8 and sha(exe.read_bytes())==binding['linked_executable']['sha256'] and sha(op.read_bytes())==sha(obj),'guest physical fixture identity')
  finally:
   if proc.poll() is None:proc.kill();proc.wait(timeout=5)
  reports[label]={'source':pin(source),'generated_source_sha256':meta['generated_sha256'],'core_sha256':meta['generated_core_sha256'],'exact_prior_A64_object':pin(obj),'trace_sha256':trace.hexdigest(),'fixture':pin(fixture.read_bytes()),'logical_rows':len(inputs),'base_native_calls':base,'extra_FP_environment_calls':extra,'dirty_high_u32_input_calls':dirty,'total_actual_native_ABI_calls':base+extra+dirty,'modes':modes,'actual_guest_output':(ready+stdout).decode(),'guest_exit':proc.returncode,'host_and_guest_caps':observed,'binding':binding,'binding_mutants':neg,'second_export_offset':other};print(label,len(inputs),base,extra,dirty,flush=True)
 strict={}
 for typ in ('f32','f64','vec2f32','vec2f64','vec4f32'):
  src=f'hia-asm.v2 hepta.hia.program.v9 fp_probe\nexports(entry)\nfn entry(x:{typ}) -> ({typ}) effects() entry(start)\nblock start(*)\n  ret(x)\nend\n'
  try:assemble_program(src)
  except ValueError as e:require(str(e)==pr['ordinary_type_refusals'][typ],'exact stock refusal');strict[typ]=str(e)
  else:raise ValueError('ordinary type admitted')
 _require_source_scope();require(not git(core,'status','--short') and len(reports)==12,'stock source unchanged');summary={'status':'ACTUAL_EXACT_1708_DETACHED_FMA_A64_GUEST_PASS','source_core':CORE,'source_tree':TREE,'prior_experiment':BASE,'prior_experiment_tree':BASE_TREE,'prior_files':PRIOR,'prior_actual_report':pin(prraw),'logical_rows':sum(x['logical_rows'] for x in reports.values()),'base_native_calls':sum(x['base_native_calls'] for x in reports.values()),'extra_FP_environment_calls':sum(x['extra_FP_environment_calls'] for x in reports.values()),'dirty_high_u32_input_calls':sum(x['dirty_high_u32_input_calls'] for x in reports.values()),'total_actual_native_ABI_calls':sum(x['total_actual_native_ABI_calls'] for x in reports.values()),'ordinary_type_refusals':strict,'original_binder':pin(br),'original_ABI_observer':pin(abi),'adapted_ABI_observer':pin(adapted),'observer_C':pin((HERE/'observer.c').read_bytes()),'tool_pins':{str(p.relative_to(root)):h for p,h in pins.items()},'physical_A64_execution':False,'ordinary_typed_or_production_authority':False,'atomic_vector_ABI':False,'reports':reports};raw=(json.dumps(summary,sort_keys=True,indent=2)+'\n').encode();require(b'/workspace/' not in raw and b'/home/' not in raw,'private paths');(out/'PUBLIC_REPORT.json.gz').write_bytes(gzip.compress(raw,mtime=0));print('PASS',summary['logical_rows'],summary['base_native_calls'],summary['extra_FP_environment_calls'],summary['dirty_high_u32_input_calls'],summary['total_actual_native_ABI_calls'],sha(raw),flush=True)
if __name__=='__main__':main()
