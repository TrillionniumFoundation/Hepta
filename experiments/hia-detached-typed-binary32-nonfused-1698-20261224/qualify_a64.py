"""Execute exact binary32 typed nonfused and six raw specialization exports under previous capped A64 guest observer."""
import argparse,ast,gzip,hashlib,importlib.util,json,os,random,resource,selectors,shutil,struct,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE='35f871a5ed95a7d6d170b64507a959a9e0aebe0d';BASE_TREE='7c59e77a92b6b4fa8fbc66a5f7171e655d79cf4c'
OBSERVER_SHA='dbcdc040f00b882bde83ce3ad293f2710c06e5008a2663c9b6776b443ea141af';HARNESS_ORIGINAL_SHA='e3d34e9b19a1f3c7c6f93c6c67b0102fa64b8e5ffb056bf6c57462790bfe2a96'
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04'
PRIOR={'raw.py': 'ecbbf6475f81b671c20975dd52bc378a17e03600ef3dc579aa25678b0b3bab54', 'numeric.py': '7781754e65d1f1496688ce2c5b03fd367518ca0b084e72ad102fb7687a8830ad', 'oracle.py': '6765f6a2e272d7c24170dadae9b5e12e488c4d1fe0b180b3e7c4c6ec26ac17a3', 'proof.py': '12afa905ab5012472b806a659116e0a269a30c43013b2d03aeaa43c8cd64f691', 'qualify.py': 'a62a0266518e8e5e9cf7343917b77b271528dbd85ac120b5a53240d60d020c08', 'binary32_nonfused.hepta': '01cb60a33a5fca09c8e0a09b41d8a128ac8832d65f9784d456e58bc885032466', 'actual/PUBLIC_REPORT.json.gz': 'fff6915622480da85f2624e5c1570feb8d23adcf13278829f095e111b8b8414a'}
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
 for n in ('hepta','prior','observer','toolcache','output'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();core=a.hepta.resolve();prior=a.prior.resolve();observer=a.observer.resolve();require(sha(observer.read_bytes())==OBSERVER_SHA,'exact #1711 observer');cache=a.toolcache.resolve();out=a.output.resolve();require(not out.exists() and not out.is_relative_to(core) and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)),'fresh disk floor');require(git(core,'rev-parse','HEAD').decode().strip()==CORE and git(core,'rev-parse','HEAD^{tree}').decode().strip()==TREE and not git(core,'status','--short'),'exact clean stock');require(all(sha((prior/k).read_bytes())==v for k,v in PRIOR.items()),'immutable prior exact files');out.mkdir(mode=0o700)
 sys.path[:0]=[str(prior),str(core)];from numeric import TYPES,lower
 from qualify import fixtures,source,cases,expected,carrier
 from raw import construct
 from oracle import exact,pairs
 from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
 from hepta.hia_agent_assembly import assemble_program
 from tools.check_hia_agent_schema_sources import _require_source_scope
 _require_source_scope();prraw=gzip.decompress((prior/'actual/PUBLIC_REPORT.json.gz').read_bytes());require(sha(prraw)=='d73e0c88751c23e929300405bec073844aaaf8019fefda7aa822ecc14fe1a4eb','exact prior binary32 actual report');pr=json.loads(prraw)
 # Original binder exact source; only anchor name changed, same relocation/function checks.
 br=git(core,'show',BINDER_REF+':'+BINDER_PATH);require(sha(br)==BINDER_SHA,'prior binder pin');bp=out/'previous_binder.py';bp.write_bytes(br);spec=importlib.util.spec_from_file_location('old_binder',bp);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);node=next(n for n in ast.parse(br).body if isinstance(n,ast.FunctionDef) and n.name=='bind');notes={'count':0}
 class Change(ast.NodeTransformer):
  def visit_Constant(self,n):
   if n.value=='binary64_mul_bits':notes['count']+=1;return ast.copy_location(ast.Name(id='EXACT_ANCHOR',ctx=ast.Load()),n)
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
 rng=random.Random(0x46503332444147);reports={};subjects=[]
 for label,typ,names,literals,ops in fixtures():
  src=source(typ,names,literals,ops);before=pr['reports'][label];require(before['source'].encode()==src,'exact prior typed source');_,g,checked,meta=lower(core,src);require(meta==before['projection'],'exact prior typed source map/Core');inputs=cases(typ,names,label,rng);trace=hashlib.sha256();pairs_target=[]
  for values in inputs:
   want=expected(typ,names,literals,ops,values);flat=[carrier(values[p]) for p in names];trace.update(json.dumps([flat,[want]]).encode()+b'\n');pairs_target.append((flat,want))
  require(trace.hexdigest()==before['trace_sha256'] and len(inputs)==before['actual_logical_rows'],'exact prior typed reference trace');subjects.append((label,'typed_entry0',src,checked,meta,before['a64_object'],pairs_target,int(typ=='f32'),len(names),trace.hexdigest()))
 raw,checked=construct(core);require(pin(raw)==pr['raw_source'] and pin(checked.canonical_bytes)==pr['raw_core'],'exact raw source and Core');raw_rows=pairs();n=len(raw_rows);trace=hashlib.sha256();data={}
 for op in ('add','sub','mul'):
  for p in ('','packed_'):data[p+op]=[]
 for i,(x,y) in enumerate(raw_rows):
  xx,yy=raw_rows[(i*17+73)%n];packed=[x|(xx<<32),y|(yy<<32)]
  for op in ('add','sub','mul'):
   v=exact(op,x,y);w=v|(exact(op,xx,yy)<<32);trace.update(struct.pack('<4Q',x,y,v,w));data[op].append(([x|0xaff1357900000000,y|0x8de2468a00000000],v));data['packed_'+op].append((packed,w))
 require(n==pr['raw_rows'] and trace.hexdigest()==pr['raw_trace_sha256'],'exact prior raw corpus trace')
 for name,entries in data.items():
  packed=name.startswith('packed_');op=name.removeprefix('packed_');anchor=('packed_' if packed else '')+'binary32_'+op+'_bits';subjects.append(('raw_'+name,anchor,raw,checked,None,pr['raw_artifacts']['a64_object'],entries,0,2,trace.hexdigest()))
 for label,anchor,source_bytes,checked,meta,prior_obj,inputs,scalar32,words,trace_sha in subjects:
  require(shutil.disk_usage(out).free>=int(3.5*(1<<30)),'disk floor');im=emit_program_aarch64_direct(checked);obj=im.object_bytes;require(pin(obj)=={k:v for k,v in prior_obj.items() if k!='executed'} and prior_obj['executed'] is False,'exact earlier unexecuted object bytes');op=out/(label+'.o');op.write_bytes(obj);results=1;rows=[];digest=14695981039346656037
  for flat,want in inputs:
   row=flat+[0x13579bdf24680000+j for j in range(words,6)]+[want,0];rows.append(struct.pack('<8Q',*row))
   for x in row:digest=((digest^x)*1099511628211)&((1<<64)-1)
  fixture=out/(label+'.bin');fixture.write_bytes(b'HIA1708A'+struct.pack('<4Q',len(inputs),words,results,scalar32)+b''.join(rows));exe=out/(label+'.elf');require(anchor=='typed_entry0' or anchor in ('binary32_add_bits','binary32_sub_bits','binary32_mul_bits','packed_binary32_add_bits','packed_binary32_sub_bits','packed_binary32_mul_bits'),'exact finite anchor');run([gcc,'--sysroot='+str(root),'-B',str(cross/'bin')+'/','-B',str(usr/'lib/gcc-cross/aarch64-linux-gnu/14')+'/','-isystem',cross/'include','-L',lib,'-O2','-static','-Wall','-Wextra','-Werror','-Wl,-z,noexecstack,--no-relax','-DTWO=0','-Dtyped_entry0='+anchor,observer,abis,op,'-o',exe],env=dict(os.environ,LD_LIBRARY_PATH=str(usr/'lib/x86_64-linux-gnu')));eraw=exe.read_bytes();ns['EXACT_ANCHOR']=anchor;binding=ns['bind'](obj,eraw,sha(obj));other=0;neg=[]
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
   stdout,stderr=proc.communicate(b'Y',timeout=60);require(proc.returncode==0 and not stderr,'A64 guest failure '+stderr.decode(errors='replace')[-1000:]);lines=stdout.decode().splitlines();samples=sum(i<16 or i%128==0 for i in range(len(inputs)));dirty=min(16,len(inputs)) if scalar32 and words else 0;base=len(inputs)*results;extra=samples*results*7;require(lines[-1]==f'PASS rows {len(inputs)} results {results} dirty {dirty} FNV {digest:016x} ABI_X0_X30_SP_X18_X19_X29_D8_D15_FPCR_FPSR','guest full row receipt');modes=[]
   for m,line in enumerate(lines[:-1]):
    f=line.split();require(f[:2]==['MODE',str(m)] and len(f)==5 and int(f[2])==(base+dirty if m==0 else samples*results),'exact mode call receipt');modes.append({'index':m,'calls':int(f[2]),'observed_fpcr':f[3],'observed_fpsr':f[4]})
   require(len(modes)==8 and sha(exe.read_bytes())==binding['linked_executable']['sha256'] and sha(op.read_bytes())==sha(obj),'guest physical fixture identity')
  finally:
   if proc.poll() is None:proc.kill();proc.wait(timeout=5)
  reports[label]={'source':pin(source_bytes),'generated_source_sha256':meta['generated_sha256'] if meta else sha(source_bytes),'core_sha256':sha(checked.canonical_bytes),'exact_prior_A64_object':pin(obj),'trace_sha256':trace_sha,'anchor':anchor,'fixture':pin(fixture.read_bytes()),'logical_rows':len(inputs),'base_native_calls':base,'extra_FP_environment_calls':extra,'dirty_high_u32_input_calls':dirty,'total_actual_native_ABI_calls':base+extra+dirty,'modes':modes,'actual_guest_output':(ready+stdout).decode(),'guest_exit':proc.returncode,'host_and_guest_caps':observed,'binding':binding,'binding_mutants':neg,'second_export_offset':other};print(label,len(inputs),base,extra,dirty,flush=True)
 strict={}
 for typ in ('f32','f64','vec2f32','vec2f64','vec4f32'):
  src=f'hia-asm.v2 hepta.hia.program.v9 fp_probe\nexports(entry)\nfn entry(x:{typ}) -> ({typ}) effects() entry(start)\nblock start(*)\n  ret(x)\nend\n'
  try:assemble_program(src)
  except ValueError as e:require(str(e)==pr['ordinary_type_refusals'][typ],'exact stock refusal');strict[typ]=str(e)
  else:raise ValueError('ordinary type admitted')
 _require_source_scope();require(not git(core,'status','--short') and len(reports)==18,'stock source unchanged');summary={'status':'ACTUAL_PURE_BINARY32_NONFUSED_TYPED_AND_RAW_A64_GUEST_PASS','source_core':CORE,'source_tree':TREE,'exact_prior_harness_commit':BASE,'exact_prior_harness_tree':BASE_TREE,'exact_prior_harness_source_sha256':HARNESS_ORIGINAL_SHA,'prior_files':PRIOR,'prior_actual_report':pin(prraw),'typed_logical_rows':sum(x['logical_rows'] for k,x in reports.items() if not k.startswith('raw_')),'raw_logical_pairs_each_export':n,'logical_rows':sum(x['logical_rows'] for x in reports.values()),'base_native_calls':sum(x['base_native_calls'] for x in reports.values()),'extra_FP_environment_calls':sum(x['extra_FP_environment_calls'] for x in reports.values()),'dirty_high_u32_input_calls':sum(x['dirty_high_u32_input_calls'] for x in reports.values()),'total_actual_native_ABI_calls':sum(x['total_actual_native_ABI_calls'] for x in reports.values()),'ordinary_type_refusals':strict,'original_binder':pin(br),'original_ABI_observer':pin(abi),'adapted_ABI_observer':pin(adapted),'observer_C':pin(observer.read_bytes()),'tool_pins':{str(p.relative_to(root)):h for p,h in pins.items()},'physical_A64_execution':False,'ordinary_typed_or_production_authority':False,'atomic_vector_ABI':False,'reports':reports};raw=(json.dumps(summary,sort_keys=True,indent=2)+'\n').encode();require(b'/workspace/' not in raw and b'/home/' not in raw,'private paths');(out/'PUBLIC_REPORT.json.gz').write_bytes(gzip.compress(raw,mtime=0));print('PASS',summary['logical_rows'],summary['base_native_calls'],summary['extra_FP_environment_calls'],summary['dirty_high_u32_input_calls'],summary['total_actual_native_ABI_calls'],sha(raw),flush=True)
if __name__=='__main__':main()
