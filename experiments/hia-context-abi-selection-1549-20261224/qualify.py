"""Actual exact stock HIA direct selector, independent canonical Core all-input proof,
and exhaustive finite machine/query cross-profile rejection controls."""
import argparse,ctypes,gzip,hashlib,json,shutil,subprocess,sys
from pathlib import Path
from manifest import *
from query import lookup
HERE=Path(__file__).resolve().parent
MASK=(1<<64)-1
def pin(b):return {'bytes':len(b),'sha256':sha(b)}
def proof(z,program,rows):
 p=program.as_dict();req(p['exports']==['select_exact'] and len(p['functions'])==1,'one pure closed entry')
 f=p['functions'][0];req(f['name']=='select_exact' and f['effects']==[] and len(f['blocks'])==1 and f['returns']==['u64'],'pure single control block')
 names=['k','d0','d1','d2','d3'];params=[{'name':n,'type':'u64'} for n in names];b=f['blocks'][0];req(f['params']==params and b['params']==params and b['term']['op']=='ret' and len(b['term']['values'])==1,'exact function signature')
 inputs=[z.BitVec(n,64) for n in names];env=dict(zip(names,inputs));count={}
 for ins in b['ops']:
  op=ins['op'];count[op]=count.get(op,0)+1;args=[env[a] for a in ins['args']];req(len(ins['out'])==1 and ins['out'][0]['name'] not in env,'unique SSA')
  if op=='const':
   req(not args and set(ins['attrs'])=={'value'} and ins['out'][0]['type']=='u64' and 0<=ins['attrs']['value']<=MASK,'closed constant');value=z.BitVecVal(ins['attrs']['value'],64)
  elif op=='compare.eq':
   req(len(args)==2 and not ins['attrs'] and ins['out'][0]['type']=='bool','closed compare');value=args[0]==args[1]
  elif op=='bool.and':
   req(len(args)==2 and not ins['attrs'] and ins['out'][0]['type']=='bool','closed and');value=z.And(*args)
  elif op=='select':
   req(len(args)==3 and not ins['attrs'] and ins['out'][0]['type']=='u64','closed select');value=z.If(*args)
  else:raise ValueError('unexpected canonical op '+op)
  env[ins['out'][0]['name']]=value
 actual=env[b['term']['values'][0]];predicates=[z.And(*[a==b for a,b in zip(inputs,[r['key'],*limbs(r['contract_sha256'])])]) for r in rows]
 solver=z.Solver();solver.set(timeout=10000);results=[]
 for r,pred in zip(rows,predicates):
  solver.push();solver.add(pred,actual!=r['id']);status=solver.check();solver.pop();req(status==z.unsat,'all-input exact row proof '+str(r['id'])+' '+str(status));results.append({'row':r['id'],'counterexample':str(status)})
 solver.push();solver.add(z.Not(z.Or(*predicates)),actual!=0);status=solver.check();solver.pop();req(status==z.unsat,'all-input unknown/wrong contract proof '+str(status))
 return {'canonical_ops':count,'all_exact_row_obligations':results,'all_other_inputs_return_zero':str(status),'unique_key_proof':'exact finite distinct 64-bit keys independently checked','input_bits':5*64,'scope':'all input mathematical Core semantics of only four decoded pure op types; no generic machine compiler refinement claim'}
def main():
 p=argparse.ArgumentParser()
 for k in ('hepta','report-map','z3-package','output'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();core=a.hepta.resolve();out=a.output.resolve();req(not out.exists() and not out.is_relative_to(core) and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)),'fresh isolated output/disk floor')
 def git(*v):return subprocess.check_output(['git','-C',str(core),*v]).decode().strip()
 req(git('rev-parse','HEAD')==CORE and git('rev-parse','HEAD^{tree}')==TREE and not git('status','--short'),'exact clean stock')
 sys.path[:0]=[str(core),str(a.z3_package.resolve())]
 from hepta.hia_agent_assembly import assemble_program
 from hepta.hia_program_native import emit_program_machine,compile_program_machine
 from hepta.hia_program_runtime import execute_program
 from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
 from tools.check_hia_agent_schema_sources import _require_source_scope
 import z3 as z
 req(z.get_version_string()=='4.15.4','exact solver');_require_source_scope();out.mkdir(mode=0o700)
 m=load_manifest(HERE/'manifest.json.gz');rebuilt=build(json.loads(a.report_map.read_bytes()));req(rebuilt==m and canonical(rebuilt)==gzip.decompress((HERE/'manifest.json.gz').read_bytes()),'exact seven original reports rebuild immutable manifest')
 rows=m['rows'];src=source(m);req(src==(HERE/'selector.hepta').read_bytes(),'exact HIA source regeneration');prog=assemble_program(src);pr=proof(z,prog,rows);print('CORE PROOF',len(pr['all_exact_row_obligations']),pr['all_other_inputs_return_zero'],flush=True)
 im=emit_program_machine(prog);obj=out/'selector.o';shared=out/'selector.so';log=[];r=compile_program_machine(im,program=prog,output=obj,kind='object',linker='/missing/no-linker',command_log=log,timeout_seconds=20);req(not log and r['claims']['direct_machine_code'] and not r['claims']['assembler_used'] and obj.read_bytes()==im.object_bytes,'stock actual native object')
 compile_program_machine(im,program=prog,output=shared,kind='shared',linker='ld',command_log=[],timeout_seconds=20);fn=ctypes.CDLL(str(shared)).select_exact;fn.argtypes=[ctypes.c_uint64]*5;fn.restype=ctypes.c_uint64
 a64=emit_program_aarch64_direct(prog);(out/'selector.a64.o').write_bytes(a64.object_bytes);expected={(r['key'],*limbs(r['contract_sha256'])):r['id'] for r in rows}
 counts={};hashes={};vm=0
 def machine(kind,v):
  nonlocal vm
  want=expected.get(tuple(v),0);got=fn(*v);req(got==want,'actual direct machine selector mismatch '+kind);counts[kind]=counts.get(kind,0)+1;hashes.setdefault(kind,hashlib.sha256()).update(b''.join(int(x).to_bytes(8,'little') for x in [*v,got]))
 def original(v):
  nonlocal vm
  res=execute_program(prog,'select_exact',list(v));req(res['status']=='returned' and res['result']==expected.get(tuple(v),0),'stock VM exact selector');vm+=1
 # Every exact key with every other full contract, including same source/packet different profile.
 for r in rows:
  for s in rows:machine('complete_key_contract_matrix',[r['key'],*limbs(s['contract_sha256'])])
  v=[r['key'],*limbs(r['contract_sha256'])];original(v)
  for i in range(5):
   for bit in range(64):
    bad=v.copy();bad[i]^=1<<bit;machine('all_single_bit_mutations',bad)
  original([v[0],v[1]^1,*v[2:]])
  for h in ('0'*64,'f'*64):machine('full_digest_extremes',[v[0],*limbs(h)])
  q=lookup(m,r['target'],r['family'],r['operation'],r['argument_shapes'],r['result_shape'],r['contract_sha256']);req(q['route_id']==r['id'] and not q['ordinary_admission'] and not q['installed'],'independent textual exact selection')
  for field,value in [('target','a64_physical_device'),('family','ordinary_typed'),('operation','unknown'),('args',['unlisted_shape']),('result','arbitrary_aggregate')]:
   d={'target':r['target'],'family':r['family'],'operation':r['operation'],'args':r['argument_shapes'],'result':r['result_shape'],'contract':r['contract_sha256']};d[field]=value;req(lookup(m,**d)['route_id']==0,'independent shape refusal')
  req(lookup(m,r['target'],r['family'],r['operation'],r['argument_shapes'],r['result_shape'])['route_id']==0 and lookup(m,r['target'],r['family'],r['operation'],r['argument_shapes'],r['result_shape'],'0'*64)['route_id']==0,'describe-only and wrong-contract refusal')
 # Explicit source-equal/vector vs actual homogeneous struct class controls.
 same_src=[];same_packet=[]
 for v in rows:
  if v['family']!='vector':continue
  hs=[h for h in rows if (h['target'],h['fixture'],h['family'])==(v['target'],v['fixture'],'hfa_input')];req(len(hs)==1,'each vector/hfa same source underlying pair');h=hs[0]
  req(v['source_sha256']==h['source_sha256'] and v['raw_core_sha256']==h['raw_core_sha256'] and v['key']!=h['key'] and v['contract_sha256']!=h['contract_sha256'],'same source not same physical contract')
  same_src.append([v['id'],h['id']]);machine('explicit_same_source_cross_family',[v['key'],*limbs(h['contract_sha256'])]);machine('explicit_same_source_cross_family',[h['key'],*limbs(v['contract_sha256'])])
  if v['adapter_packet']==h['adapter_packet']:same_packet.append([v['id'],h['id']])
 req(len(same_src)==24 and same_packet,'exact profile distinction despite identical source/packet')
 for r in rows[:8]:
  q=lookup(m,r['target'],r['family'],r['operation'],r['argument_shapes'],r['result_shape'],'bad');req(q['route_id']==0,'malformed digest refusal')
 for v in ([0,0,0,0,0],[MASK]*5,[1,0,0,0,0]):machine('reserved_or_unknown_key',v);original(v)
 modified=json.loads(canonical(m));modified['rows'][0]['family']='vector';rr=dict(modified['rows'][0]);rr.pop('contract_sha256');modified['rows'][0]['contract_sha256']=digest(rr);bad=out/'mutated.json.gz';bad.write_bytes(gzip.compress(canonical(modified),mtime=0))
 try:load_manifest(bad)
 except ValueError as e:manifest_refusal=str(e)
 else:raise ValueError('mutated manifest unexpectedly admitted')
 _require_source_scope();req(not git('status','--short'),'stock untouched')
 report={'status':'DETACHED_CONTEXTUAL_ABI_EVIDENCE_SELECTOR_ACTUAL_PASS','core':CORE,'tree':TREE,'manifest_sha256':MANIFEST_SHA,'manifest_rows':len(rows),'prior_report_pins':m['reports'],'manifest_tamper_refusal':manifest_refusal,'actual_stock_direct_object':pin(obj.read_bytes()),'actual_native_shared':pin(shared.read_bytes()),'a64_selector_object_only_not_executed':pin(a64.object_bytes),'source':pin(src),'canonical_core':pin(prog.canonical_bytes),'proof':pr,'native_actual_queries':counts,'native_query_transcript_hashes':{k:v.hexdigest() for k,v in hashes.items()},'actual_stock_VM_queries':vm,'independent_text_queries':len(rows)*8+8,'same_source_vector_vs_HFA_pairs':same_src,'same_adapter_packet_distinct_profile_pairs':same_packet,'ordinary_admission':False,'installed':False,'new_A64_execution':False,'scope':'exact previously observed evidence lookup only; no execution/invocation/admission decision or owner authority'}
 raw=canonical(report);req(b'/workspace/' not in raw and b'/home/' not in raw,'private paths');(out/'PUBLIC_REPORT.json.gz').write_bytes(gzip.compress(raw,mtime=0));print('PASS',sum(counts.values()),counts,'VM',vm,'SHA',sha(raw),flush=True)
if __name__=='__main__':main()
