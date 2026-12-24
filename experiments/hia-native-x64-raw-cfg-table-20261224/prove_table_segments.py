"""All-input Core equivalence of directly emitted branchy and select DFA segments."""
import json,sys,hashlib
from pathlib import Path
import z3
core,old,new=map(Path,sys.argv[1:4]);sys.path.insert(0,str(core.resolve()))
from hepta.hia_agent_assembly import assemble_program
sha=lambda b:hashlib.sha256(b).hexdigest()
shift_counts=[]
def eval_func(f,v,call_model=None):
 blocks={b['id']:b for b in f['blocks']}
 def go(name,vals,seen):
  assert name not in seen
  b=blocks[name];assert len(b['params'])==len(vals)
  env={p['name']:x for p,x in zip(b['params'],vals)}
  for op in b['ops']:
   a=[env[k] for k in op['args']];t=op['op']
   if t=='const':x=z3.BitVecVal(op['attrs']['value'],64)
   elif t=='int.mul.wrap':x=a[0]*a[1]
   elif t=='int.add.wrap':x=a[0]+a[1]
   elif t=='int.sub.wrap':x=a[0]-a[1]
   elif t=='bit.and':x=a[0]&a[1]
   elif t=='int.shr.checked':shift_counts.append(a[1]);x=z3.LShR(a[0],a[1])
   elif t=='compare.eq':x=a[0]==a[1]
   elif t=='compare.lt':x=z3.ULT(a[0],a[1])
   elif t=='compare.ge':x=z3.UGE(a[0],a[1])
   elif t=='select':x=z3.If(*a)
   elif t=='call' and call_model is not None:x=call_model[op['attrs']['function']](*a)
   else:raise ValueError(t)
   assert len(op['out'])==1;env[op['out'][0]['name']]=x
  t=b['term']
  if t['op']=='ret':assert len(t['values'])==1;return env[t['values'][0]]
  def edge(e):return go(e['target'],[env[x] for x in e['args']],seen|{name})
  if t['op']=='branch':return z3.If(env[t['cond']],edge(t['then']),edge(t['else']))
  if t['op']=='jump':return edge(t)
  raise ValueError(t['op'])
 return go(f['entry'],v,set())
def load(path):return json.loads(assemble_program(path.read_bytes()).canonical_bytes)
reports={}
for n in ('diamond','loop'):
 a=load(old/n/f'raw_{n}.hepta');b=load(new/n/f'raw_{n}.hepta')
 fa={x['name']:x for x in a['functions']};fb={x['name']:x for x in b['functions']};assert fa.keys()==fb.keys()
 proofs=[]
 for name,x in fa.items():
  y=fb[name]
  if name=='transition':continue
  if not name.startswith('dfa_'):assert x==y;continue
  shift_counts.clear();v=z3.BitVecs('phase byte',64);lhs=eval_func(x,v);rhs=eval_func(y,v)
  safety=z3.Solver();safety.set(timeout=10000);safety.add(z3.Or(*[z3.UGE(q,64) for q in shift_counts]));assert safety.check()==z3.unsat
  s=z3.Solver();s.set(timeout=10000);s.add(lhs!=rhs);result=s.check();print(n,name,result,s.reason_unknown() if result==z3.unknown else "",flush=True);assert result==z3.unsat
  proofs.append({'function':name,'old_blocks':len(x['blocks']),'new_blocks':len(y['blocks']),'all_input_unsat_sha256':sha(s.to_smt2().encode()),'shift_range_unsat_sha256':sha(safety.to_smt2().encode())})
 uf={name:z3.Function(name,z3.BitVecSort(64),z3.BitVecSort(64),z3.BitVecSort(64)) for name in fa if name.startswith('dfa_')}
 v=z3.BitVecs('dispatch_phase dispatch_byte',64);lhs=eval_func(fa['transition'],v,uf);rhs=eval_func(fb['transition'],v,uf)
 s=z3.Solver();s.set(timeout=10000);s.add(lhs!=rhs);assert s.check()==z3.unsat
 reports[n]={'proofs':proofs,'identical_nonsegment_functions':len(fa)-len(proofs)-1,'dispatch_composition_unsat_sha256':sha(s.to_smt2().encode())}
(new/'SEGMENT_PROOFS.json').write_text(json.dumps(reports,sort_keys=True,indent=2)+'\n')
print({k:len(v['proofs']) for k,v in reports.items()})
