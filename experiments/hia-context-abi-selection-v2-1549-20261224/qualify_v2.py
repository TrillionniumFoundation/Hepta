"""Actual v1/v2 original-stock direct native exact selector comparison and all-input proof."""
import argparse,ctypes,gzip,hashlib,json,shutil,subprocess,sys
from pathlib import Path
from manifest_v2 import *
from query_v2 import lookup
HERE=Path(__file__).resolve().parent;MASK=(1<<64)-1
def pin(b):return {'bytes':len(b),'sha256':sha(b)}
def symbolic(z,program,inputs):
 x=program.as_dict();req(x['exports']==['select_exact'] and len(x['functions'])==1,'one exact pure entry');f=x['functions'][0];b=f['blocks'][0];names=['k','d0','d1','d2','d3'];params=[{'name':n,'type':'u64'} for n in names];req(f['name']=='select_exact' and not f['effects'] and len(f['blocks'])==1 and f['params']==params and b['params']==params and f['returns']==['u64'] and b['term']['op']=='ret','exact canonical pure signature')
 env=dict(zip(names,inputs))
 for ins in b['ops']:
  op=ins['op'];out=ins['out'];a=[env[n] for n in ins['args']];req(len(out)==1 and out[0]['name'] not in env,'canonical SSA')
  if op=='const':req(not a and set(ins['attrs'])=={'value'} and 0<=ins['attrs']['value']<=MASK and out[0]['type']=='u64','constant');v=z.BitVecVal(ins['attrs']['value'],64)
  elif op=='compare.eq':req(len(a)==2 and not ins['attrs'] and out[0]['type']=='bool','compare');v=a[0]==a[1]
  elif op=='bool.and':req(len(a)==2 and not ins['attrs'] and out[0]['type']=='bool','and');v=z.And(*a)
  elif op=='select':req(len(a)==3 and not ins['attrs'] and out[0]['type']=='u64','select');v=z.If(*a)
  else:raise ValueError('unexpected canonical op')
  env[out[0]['name']]=v
 return env[b['term']['values'][0]],b['ops']
def main():
 p=argparse.ArgumentParser()
 for k in ('hepta','v1-dir','pressure-report','pressure-controls','z3-package','output'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();core=a.hepta.resolve();out=a.output.resolve();v1path=a.v1_dir.resolve();req(not out.exists() and not out.is_relative_to(core) and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)),'fresh output disk floor')
 def git(*v):return subprocess.check_output(['git','-C',str(core),*v]).decode().strip()
 v1module,v1=load_v1(v1path);req(git('rev-parse','HEAD')==v1['core'] and git('rev-parse','HEAD^{tree}')==v1['tree'] and not git('status','--short'),'exact clean stock')
 sys.path[:0]=[str(v1path),str(core),str(a.z3_package.resolve())]
 from hepta.hia_agent_assembly import assemble_program
 from hepta.hia_program_native import emit_program_machine,compile_program_machine
 from hepta.hia_program_runtime import execute_program
 from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
 from tools.check_hia_agent_schema_sources import _require_source_scope
 from qualify import proof as original_row_proof
 import z3 as z
 req(z.get_version_string()=='4.15.4','exact solver');_require_source_scope();out.mkdir(mode=0o700)
 m=load_manifest(HERE/'manifest.json.gz');req(build(v1module,v1,a.pressure_report,a.pressure_controls)==m,'exact immutable rebuild')
 oldrows=v1['rows'];newrows=m['rows'];req(canonical(oldrows)==canonical(newrows[:110]),'all v1 rows byte-exact')
 oldsrc=(v1path/'selector.hepta').read_bytes();newsrc=source(v1module,m);req(newsrc==(HERE/'selector_v2.hepta').read_bytes(),'actual exact selector regeneration')
 oldprog=assemble_program(oldsrc);newprog=assemble_program(newsrc);pr=original_row_proof(z,newprog,newrows)
 inp=[z.BitVec(n,64) for n in ('k','d0','d1','d2','d3')];old,oldops=symbolic(z,oldprog,inp);new,newops=symbolic(z,newprog,inp);req(oldops==newops[:len(oldops)],'exact unchanged v1 canonical op prefix');s=z.Solver();s.set(timeout=10000);newpred=[z.And(*[a==b for a,b in zip(inp,[r['key'],*limbs(r['contract_sha256'])])]) for r in newrows[110:]]
 outcomes={}
 for key,cond in [('legacy_namespace_all_inputs',inp[0]&NS==0),('all_inputs_except_six_exact_new_contracts',z.Not(z.Or(*newpred)))]:
  s.push();s.add(cond,old!=new);st=s.check();s.pop();req(st==z.unsat,'v1 equivalence '+key);outcomes[key]=str(st)
 for r,pred in zip(newrows[110:],newpred):
  s.push();s.add(pred,z.Or(old!=0,new!=r['id']));st=s.check();s.pop();req(st==z.unsat,'new contract exact legacy refusal');outcomes['new_contract_'+str(r['id'])]=str(st)
 print('PROOF',len(pr['all_exact_row_obligations']),pr['all_other_inputs_return_zero'],outcomes,flush=True)
 def compile_native(name,program):
  im=emit_program_machine(program);obj=out/(name+'.o');shared=out/(name+'.so');log=[];r=compile_program_machine(im,program=program,output=obj,kind='object',linker='/missing/no-linker',command_log=log,timeout_seconds=20);req(not log and r['claims']['direct_machine_code'] and not r['claims']['assembler_used'] and obj.read_bytes()==im.object_bytes,'stock direct object')
  compile_program_machine(im,program=program,output=shared,kind='shared',linker='ld',command_log=[],timeout_seconds=20);dll=ctypes.CDLL(str(shared));fn=dll.select_exact;fn.argtypes=[ctypes.c_uint64]*5;fn.restype=ctypes.c_uint64;return dll,fn,pin(obj.read_bytes()),pin(shared.read_bytes())
 olddll,of,oo,os=compile_native('v1',oldprog);newdll,nf,no,ns=compile_native('v2',newprog);req(oo['sha256']=='b0f0ee479ec67dde2e187a7cb0db6a35589e4b126a1925e1dafe71615f868a5f','exact original v1 stock produced direct object')
 a64=emit_program_aarch64_direct(newprog);(out/'v2.a64.o').write_bytes(a64.object_bytes)
 oldmap={(r['key'],*limbs(r['contract_sha256'])):r['id'] for r in oldrows};newmap={(r['key'],*limbs(r['contract_sha256'])):r['id'] for r in newrows};counts={};hashes={};vm=0;textcounts={};old_legacy_corpus=0
 def actual(kind,v,legacy=False):
  nonlocal old_legacy_corpus
  key=tuple(v);old_expected=oldmap.get(key,0);new_expected=newmap.get(key,0);oa=of(*v);na=nf(*v);req(oa==old_expected and na==new_expected,'actual original-vs-new selector comparison '+kind)
  if legacy:old_legacy_corpus+=1;req(oa==na,'legacy actual query changed')
  counts[kind]=counts.get(kind,0)+1;hashes.setdefault(kind,hashlib.sha256()).update(b''.join(int(x).to_bytes(8,'little') for x in [*v,oa,na]))
 def original_vm(v):
  nonlocal vm
  res=execute_program(newprog,'select_exact',list(v));req(res['status']=='returned' and res['result']==newmap.get(tuple(v),0),'original VM exact v2 result');vm+=1
 def txt(kind,r,expect,**delta):
  d={'target':r['target'],'family':r['family'],'operation':r['operation'],'args':r['argument_shapes'],'result':r['result_shape'],'contract':r['contract_sha256']}
  if r['family']=='stack_pressure':d.update(logical_arity=3,selected=r['selected_physical_indices'])
  d.update(delta);v=lookup(m,**d);req(v['route_id']==expect and not v['installed'] and not v['ordinary_admission'],'independent textual '+kind);textcounts[kind]=textcounts.get(kind,0)+1
 # Entire v1 previous corpus is reproduced inside this v2 superset.
 for r in newrows:
  for srow in newrows:actual('full_key_contract_matrix',[r['key'],*limbs(srow['contract_sha256'])],r['id']<=110 and srow['id']<=110)
  v=[r['key'],*limbs(r['contract_sha256'])];original_vm(v)
  for i in range(5):
   for bit in range(64):
    bad=v.copy();bad[i]^=1<<bit;actual('all_single_bit_mutations',bad,r['id']<=110)
  original_vm([v[0],v[1]^1,*v[2:]])
  for h in ('0'*64,'f'*64):actual('full_digest_extremes',[r['key'],*limbs(h)],r['id']<=110)
  txt('exact',r,r['id'])
  for field,value in [('target','a64_physical_device'),('family','ordinary_typed'),('operation','unknown'),('args',['unlisted_shape']),('result','arbitrary_aggregate')]:txt('unknown_physical_shape',r,0,**{field:value})
  txt('describe_only',r,0,contract=None);txt('wrong_digest',r,0,contract='0'*64)
  if r['family']=='stack_pressure':
   txt('wrong_logic_arity',r,0,logical_arity=r['physical_arity']);txt('missing_logic_arity',r,0,logical_arity=None);txt('wrong_mapping',r,0,selected=[0,1,2]);txt('missing_mapping',r,0,selected=None)
   txt('ordinary_scalar_masquerade',r,0,family='scalar')
   # Clearing marker never aliases any v1 key.
   actual('extension_marker_refused',[v[0]&~NS,*v[1:]])
  else:
   txt('legacy_unlisted_pressure_metadata',r,0,logical_arity=3,selected=[0,1,2])
 same=[]
 for v in oldrows:
  if v['family']!='vector':continue
  h=next(h for h in oldrows if (h['target'],h['fixture'],h['family'])==(v['target'],v['fixture'],'hfa_input'));req(v['source_sha256']==h['source_sha256'] and v['key']!=h['key'],'exact prior same-source incompatible family')
  actual('explicit_same_source_cross_family',[v['key'],*limbs(h['contract_sha256'])],True);actual('explicit_same_source_cross_family',[h['key'],*limbs(v['contract_sha256'])],True);same.append([v['id'],h['id']])
 for v in ([0,0,0,0,0],[MASK]*5,[1,0,0,0,0]):actual('reserved_or_unknown_key',v,True);original_vm(v)
 for r in oldrows[:8]:txt('malformed_digest',r,0,contract='bad')
 req(old_legacy_corpus==47571 and len(same)==24,'entire exact v1 native negative and positive corpus rerun')
 modified=json.loads(canonical(m));modified['rows'][110]['logical_arity']=9;rr=dict(modified['rows'][110]);rr.pop('contract_sha256');modified['rows'][110]['contract_sha256']=digest(rr);bad=out/'mutated.json.gz';bad.write_bytes(gzip.compress(canonical(modified),mtime=0))
 try:load_manifest(bad)
 except ValueError as e:tamper=str(e)
 else:raise ValueError('tampered v2 manifest unexpectedly admitted')
 _require_source_scope();req(not git('status','--short'),'stock unchanged')
 report={'status':'DETACHED_CONTEXTUAL_ABI_V2_EXACT_ADDITIVE_EXTENSION_PASS','v1_manifest_sha256':V1_MANIFEST,'v2_manifest_sha256':MANIFEST_SHA,'v1_rows_exact':110,'v2_rows':116,'pressure_ids':[r['id'] for r in newrows[110:]],'pressure_source_report':m['pressure_report'],'old_canonical_op_prefix':len(oldops),'new_canonical_ops':len(newops),'v2_all_input_core_proof':pr,'v1_equivalence_all_input_proofs':outcomes,'v1_original_native_object':oo,'v1_shared':os,'v2_native_object':no,'v2_shared':ns,'v2_A64_object_only_not_executed':pin(a64.object_bytes),'v2_source':pin(newsrc),'v2_canonical_core':pin(newprog.canonical_bytes),'exact_v1_legacy_actual_queries_reproduced':old_legacy_corpus,'native_queries_both_selectors':counts,'native_comparison_transcript_hashes':{k:v.hexdigest() for k,v in hashes.items()},'actual_v2_stock_VM_queries':vm,'independent_text_queries':textcounts,'tampered_manifest_refusal':tamper,'ordinary_admission':False,'installed':False,'old_A64_reexecution':False,'scope':'exact separate v2 evidence lookup; not ordinary ABI admission, installation or invocation'}
 raw=canonical(report);req(b'/workspace/' not in raw and b'/home/' not in raw,'private paths');(out/'PUBLIC_REPORT.json.gz').write_bytes(gzip.compress(raw,mtime=0));print('PASS',sum(counts.values()),counts,'legacy',old_legacy_corpus,'VM',vm,'SHA',sha(raw),flush=True)
if __name__=='__main__':main()
