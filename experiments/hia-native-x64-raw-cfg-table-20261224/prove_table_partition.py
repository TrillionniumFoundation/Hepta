"""Independent exhaustive packed-key partition proof after the monolithic SMT timeout."""
import ast,json,sys,hashlib
from pathlib import Path
import z3
core,old,new=map(Path,sys.argv[1:4]);sys.path.insert(0,str(core.resolve()))
from hepta.hia_agent_assembly import assemble_program
sha=lambda x:hashlib.sha256(x).hexdigest()
tree=ast.parse((new/'prove_table_segments.py').read_text())
ns={'z3':z3,'shift_counts':[]}
exec(compile(ast.Module(body=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='eval_func'],type_ignores=[]),'independent-core-evaluator','exec'),ns)
eval_func=ns['eval_func'];shifts=ns['shift_counts']
def load(p):return {x['name']:x for x in json.loads(assemble_program(p.read_bytes()).canonical_bytes)['functions']}
def certify(expr):
 s=z3.Solver();s.set(timeout=10000);s.add(expr);r=s.check()
 if r!=z3.unsat:
  print('proof not UNSAT',r,s.reason_unknown() if r==z3.unknown else '',flush=True);raise RuntimeError(str(r))
 return sha(s.to_smt2().encode())
report={}
for profile in ('diamond','loop'):
 a=load(old/profile/f'raw_{profile}.hepta');b=load(new/profile/f'raw_{profile}.hepta');assert a.keys()==b.keys()
 segments=[]
 for name,x in a.items():
  y=b[name]
  if name=='transition':continue
  if not name.startswith('dfa_'):assert x==y;continue
  first=int(name.split('_')[1])*24
  p,q,K=z3.BitVecs('phase byte packed_key',64);packed=p*256+q
  shifts.clear();lhs=eval_func(x,[p,q]);rhs=eval_func(y,[p,q])
  safe=certify(z3.Or(*[z3.UGE(q,64) for q in shifts]))
  A=z3.simplify(eval_func(x,[z3.BitVecVal(0,64),K]));B=z3.simplify(eval_func(y,[z3.BitVecVal(0,64),K]))
  # Exact normalization from arbitrary original inputs to one packed key.
  norm_old=certify(z3.simplify(lhs!=z3.substitute(A,(K,packed))))
  norm_new=certify(z3.simplify(rhs!=z3.substitute(B,(K,packed))))
  proofs=[]
  for offset in range(24):
   byte=z3.BitVec('low_byte',8);key=z3.BitVecVal((first+offset)<<8,64)|z3.ZeroExt(56,byte)
   A1=z3.simplify(z3.substitute(A,(K,key)));B1=z3.simplify(z3.substitute(B,(K,key)))
   proofs.append(certify(z3.simplify(A1!=B1)))
  high=z3.LShR(K,8);outside=z3.Or(z3.ULT(high,first),z3.UGE(high,first+24));M=z3.BitVecVal((1<<64)-1,64)
  outA=certify(z3.And(outside,A!=M));outB=certify(z3.And(outside,B!=M))
  coverage=certify(z3.Not(z3.Or(outside,*[high==first+i for i in range(24)])))
  segments.append({'function':name,'checked_shift_safety':safe,'normalization_old':norm_old,'normalization_new':norm_new,'per_state_8bit_equivalence':proofs,'outside_old':outA,'outside_new':outB,'complete_domain_partition':coverage})
  print(profile,name,'PASS',flush=True)
 uf={name:z3.Function(name,z3.BitVecSort(64),z3.BitVecSort(64),z3.BitVecSort(64)) for name in a if name.startswith('dfa_')}
 v=z3.BitVecs('dispatch_phase dispatch_byte',64)
 dispatch=certify(eval_func(a['transition'],v,uf)!=eval_func(b['transition'],v,uf))
 report[profile]={'segments':segments,'dispatch_composition_unsat_sha256':dispatch,'unchanged_raw_step_and_finish':True}
(new/'PARTITION_PROOFS.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
print({k:len(v['segments']) for k,v in report.items()})
