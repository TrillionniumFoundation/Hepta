"""Actual stock module validation rebuild, pure native module evidence selector,
independent all-input proof and cross-module/ABI source-contract query controls."""
import argparse,copy,ctypes,gzip,hashlib,json,os,shutil,subprocess,sys
from pathlib import Path
from manifest import *
from query_module import exact_request,lookup
HERE=Path(__file__).resolve().parent;MASK=(1<<64)-1
def pin(b):return {'bytes':len(b),'sha256':sha(b)}
def proof(z,program,rows):
 p=program.as_dict();req(p['exports']==['select_exact'] and len(p['functions'])==1,'one pure exact function');f=p['functions'][0];b=f['blocks'][0];names=['k','d0','d1','d2','d3'];params=[{'name':n,'type':'u64'} for n in names];req(f['name']=='select_exact' and not f['effects'] and len(f['blocks'])==1 and f['params']==params and b['params']==params and f['returns']==['u64'] and b['term']['op']=='ret','closed pure canonical signature')
 inputs=[z.BitVec(n,64) for n in names];env=dict(zip(names,inputs));counts={}
 for ins in b['ops']:
  op=ins['op'];a=[env[n] for n in ins['args']];out=ins['out'];req(len(out)==1 and out[0]['name'] not in env,'unique SSA');counts[op]=counts.get(op,0)+1
  if op=='const':req(not a and set(ins['attrs'])=={'value'} and 0<=ins['attrs']['value']<=MASK and out[0]['type']=='u64','const');v=z.BitVecVal(ins['attrs']['value'],64)
  elif op=='compare.eq':req(len(a)==2 and not ins['attrs'] and out[0]['type']=='bool','eq');v=a[0]==a[1]
  elif op=='bool.and':req(len(a)==2 and not ins['attrs'] and out[0]['type']=='bool','and');v=z.And(*a)
  elif op=='select':req(len(a)==3 and not ins['attrs'] and out[0]['type']=='u64','select');v=z.If(*a)
  else:raise ValueError('unexpected canonical op')
  env[out[0]['name']]=v
 actual=env[b['term']['values'][0]];preds=[z.And(*[a==v for a,v in zip(inputs,[r['key'],*limbs(r['contract_sha256'])])]) for r in rows];s=z.Solver();s.set(timeout=10000);statuses=[]
 for r,pred in zip(rows,preds):
  s.push();s.add(pred,actual!=r['id']);st=s.check();s.pop();req(st==z.unsat,'exact row all-input proof '+str(r['id']));statuses.append(str(st))
 s.add(z.Not(z.Or(*preds)),actual!=0);st=s.check();req(st==z.unsat,'all unmatched contract refusal proof');return {'canonical_ops':counts,'all_exact_rows_counterexample':statuses,'all_other_inputs_return_zero':str(st),'scope':'actual canonical Core closed pure expression over five u64; not general native refinement or module graph authority'}
def main():
 p=argparse.ArgumentParser()
 for k in ('hepta','unified','kernel-map','abi-v2','runtime-index','runtime-report','reports','z3-package','output'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();core=a.hepta.resolve();out=a.output.resolve();req(not out.exists() and not out.is_relative_to(core) and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)),'fresh isolated output disk floor')
 sys.path[:0]=[str(core),str(a.z3_package.resolve())]
 import z3 as z
 from hepta.hia_agent_assembly import assemble_program
 from hepta.hia_program_native import emit_program_machine,compile_program_machine
 from hepta.hia_program_runtime import execute_program
 from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
 from tools.check_hia_agent_schema_sources import _require_source_scope
 req(z.get_version_string()=='4.15.4','pinned solver');_require_source_scope();out.mkdir(mode=0o700)
 m=load_manifest(HERE/'manifest.json.gz');rebuilt=build(core,a.unified,a.kernel_map,a.abi_v2,a.runtime_index,a.runtime_report,json.loads(a.reports.read_bytes()));req(canonical(rebuilt)==canonical(m),'actual stock module validation exact deterministic rebuild')
 env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1');test=subprocess.run([sys.executable,'-B','-m','unittest','tests.test_hia_module_interface.ClosedModuleInterfaceTests'],cwd=core,env=env,capture_output=True,timeout=60);req(test.returncode==0 and b'Ran 4 tests' in test.stderr and b'OK' in test.stderr,'actual original stock closed module test suite');(out/'stock-tests.log').write_bytes(test.stdout+test.stderr)
 print('STOCK CLOSED MODULE',len(m['modules']),len(m['rows']),sum(len(x['stock_refusals']) for x in m['modules']),len(m['stock_same_descriptor_distinct_module_pairs']),flush=True)
 src=source(m);req(src==(HERE/'selector.hepta').read_bytes(),'exact selector source');prog=assemble_program(src);pr=proof(z,prog,m['rows']);print('PROOF',len(pr['all_exact_rows_counterexample']),pr['all_other_inputs_return_zero'],flush=True)
 im=emit_program_machine(prog);obj=out/'selector.o';so=out/'selector.so';log=[];r=compile_program_machine(im,program=prog,output=obj,kind='object',linker='/missing/no-linker',command_log=log,timeout_seconds=20);req(not log and r['claims']['direct_machine_code'] and not r['claims']['assembler_used'] and obj.read_bytes()==im.object_bytes,'actual direct object');compile_program_machine(im,program=prog,output=so,kind='shared',linker='ld',command_log=[],timeout_seconds=20);dll=ctypes.CDLL(str(so));fn=dll.select_exact;fn.argtypes=[ctypes.c_uint64]*5;fn.restype=ctypes.c_uint64
 a64=emit_program_aarch64_direct(prog);(out/'selector.a64.o').write_bytes(a64.object_bytes)
 rows=m['rows'];expected={(r['key'],*limbs(r['contract_sha256'])):r['id'] for r in rows};counts={};hashes={};vm=0;textcounts={}
 def native(kind,v):
  y=fn(*v);req(y==expected.get(tuple(v),0),'actual direct selector mismatch '+kind);counts[kind]=counts.get(kind,0)+1;hashes.setdefault(kind,hashlib.sha256()).update(b''.join(int(x).to_bytes(8,'little') for x in [*v,y]))
 def vmrun(v):
  nonlocal vm
  result=execute_program(prog,'select_exact',list(v));req(result['status']=='returned' and result['result']==expected.get(tuple(v),0),'actual original VM selector');vm+=1
 def txt(kind,q,want):
  y=lookup(m,q);req(y['route_id']==want and not y['ordinary_admission'] and not y['installed'] and not y['execution_authority_granted'] and not y['native_import_resolution_qualified'],'independent textual query '+kind);textcounts[kind]=textcounts.get(kind,0)+1
 for r in rows:
  for s in rows:native('complete_key_contract_matrix',[r['key'],*limbs(s['contract_sha256'])])
  v=[r['key'],*limbs(r['contract_sha256'])];vmrun(v);vmrun([v[0],v[1]^1,*v[2:]])
  for i in range(5):
   for bit in range(64):
    bad=v.copy();bad[i]^=1<<bit;native('all_320_bit_mutations',bad)
  q=exact_request(r);txt('exact_module_source_ABI_contract',q,r['id']);txt('describe_only',{'abi_route_id':r['id'],'module_id':r['module_id']},0)
  for field,value in [('raw_core_sha256','0'*64),('stock_interface_sha256','0'*64),('module_namespace','wrong_namespace'),('logical_module_stock_target','aarch64-unknown-linux-gnu'),('physical_target_scope','physical_a64_device'),('physical_family','ordinary_typed'),('physical_argument_shapes',['wrong_shape']),('physical_result_shape','wrong_shape'),('physical_arity',r['physical_arity']+1),('semantic_source_arity',r['semantic_source_arity']+1),('semantic_source_parameters',[]),('selected_physical_indices',[1,2,3]),('abi_contract_sha256','0'*64),('runtime_source_candidate','unrelated'),('runtime_actual_receipt_binding_sha256','0'*64),('contract_sha256','0'*64)]:
   t=copy.deepcopy(q);t[field]=value;txt('wrong_exact_module_ABI_field',t,0)
  for field,value in [('symbol','other_public_export'),('params',['f64']),('effects',[]),('return_loans',[0])]:
   t=copy.deepcopy(q);t['public_exports'][0][field]=value;txt('wrong_public_signature',t,0)
  for field,value in [('alias','other_ref'),('namespace','other_module'),('symbol','other_symbol'),('params',['u32']),('effects',[]),('return_loans',[0])]:
   t=copy.deepcopy(q);t['declared_import_references'][0]['import_contract'][field]=value
   # A u32 single parameter can coincide with actual signature: force an
   # incompatible parameter list for every row instead of claiming false negative.
   if t==q:t['declared_import_references'][0]['import_contract'][field]=['readbuf']
   txt('wrong_import_reference_signature',t,0)
  t=copy.deepcopy(q);t['declared_import_references'][0]['provider_core_sha256']='0'*64;txt('wrong_import_provider_source',t,0)
  if r['selected_physical_indices'] is not None:
   t=copy.deepcopy(q);t['selected_physical_indices'][0]=False;txt('boolean_not_physical_index',t,0)
 # Same stock descriptor does not bind source identity: actual previous stock
 # compatibility observation plus cross source module selector negative controls.
 for pair in m['stock_same_descriptor_distinct_module_pairs']:
  r=next(r for r in rows if r['module_id']==pair['first']);s=next(r for r in rows if r['module_id']==pair['second']);req(r['stock_interface_sha256']==s['stock_interface_sha256'] and r['raw_core_sha256']!=s['raw_core_sha256'],'actual stock compatibility distinct content')
  native('same_descriptor_distinct_module_digest',[r['key'],*limbs(s['contract_sha256'])]);native('same_descriptor_distinct_module_digest',[s['key'],*limbs(r['contract_sha256'])])
  q=exact_request(r);q['raw_core_sha256']=s['raw_core_sha256'];txt('same_descriptor_wrong_source',q,0)
  q=exact_request(r);q['module_id']=s['module_id'];txt('same_descriptor_wrong_module_id',q,0)
 for v in ([0,0,0,0,0],[MASK]*5,[1,0,0,0,0]):native('unknown_reserved',v);vmrun(v)
 altered=json.loads(canonical(m));altered['rows'][0]['module_namespace']='bad';d=dict(altered['rows'][0]);d.pop('contract_sha256');altered['rows'][0]['contract_sha256']=digest(d);bad=out/'tampered.json.gz';bad.write_bytes(gzip.compress(canonical(altered),mtime=0))
 try:load_manifest(bad)
 except ValueError as e:tamper=str(e)
 else:raise ValueError('tampered manifest admitted')
 _require_source_scope()
 report={'status':'DETACHED_MODULE_INTERFACE_PHYSICAL_ABI_EVIDENCE_ACTUAL_PASS','core':CORE,'tree':TREE,'manifest_sha256':MANIFEST_SHA,'modules':len(m['modules']),'ABI_rows':len(rows),'actual_stock_closed_module_describe_validate':len(m['modules']),'actual_stock_module_negative_checks':sum(len(x['stock_refusals']) for x in m['modules']),'stock_original_closed_tests_passed':4,'stock_original_fixture_framing':m['stock_fixture_evidence'],'stock_same_descriptor_different_source_actual_pairs':m['stock_same_descriptor_distinct_module_pairs'],'module_native_import_resolution_qualified':False,'native_actual_selector_queries':counts,'native_query_transcript_hashes':{k:v.hexdigest() for k,v in hashes.items()},'actual_stock_VM':vm,'independent_text_queries':textcounts,'tampered_manifest_refusal':tamper,'proof':pr,'selector_source':pin(src),'selector_core':pin(prog.canonical_bytes),'selector_x64_object':pin(obj.read_bytes()),'selector_x64_shared':pin(so.read_bytes()),'selector_A64_object_only_not_executed':pin(a64.object_bytes),'original_ABI_commit':ABI_HEAD,'original_Runtime_commit':RUNTIME_HEAD,'ordinary_admission':False,'installed':False,'execution_authority_granted':False}
 raw=canonical(report);req(b'/workspace/' not in raw and b'/home/' not in raw,'private paths');(out/'PUBLIC_REPORT.json.gz').write_bytes(gzip.compress(raw,mtime=0));print('PASS',sum(counts.values()),counts,'VM',vm,'text',sum(textcounts.values()),'SHA',sha(raw),flush=True)
if __name__=='__main__':main()
