"""Use the frozen #1549 explicit scalar profiles. No general compiler or default changes."""
import argparse,json,hashlib,time
from pathlib import Path
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_core_api import (build_x64_scaled_affine_object,validate_x64_scaled_affine_object,build_x64_acyclic_branch_object,validate_x64_acyclic_branch_object)
from hepta.hia_x64_scalar_leaf_module_validation import bind_x64_leaf_module_object
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(o):return json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def rec(p,b):p.write_bytes(b)
def main():
 p=argparse.ArgumentParser();p.add_argument("repo",type=Path);p.add_argument("stock",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
 out=a.output;out.mkdir(exist_ok=False)
 stock=a.stock.read_bytes();assert sha(stock)=="33522e8849ad2ebf64f25d3c1b3edb89a76e8cba69cf1c7dde005fd561296111"
 core=assemble_program(stock);assert core.sha256=="94d42e3071799677aace072d60c60fdc6013540c34a1b4f62a1db43a2983a6e0"
 funcs={f['name']:f for f in core.as_dict()['functions']}
 spans={};lines=stock.decode().splitlines(keepends=True)
 n=None
 for line in lines:
  if line.startswith('fn '):n=line[3:].split('(')[0];spans[n]=''
  if n:spans[n]+=line
  if line=='end\n':n=None
 def source(ns,name):
  raw=('hia-asm.v1 hepta.hia.program.v8 '+name+'\nexports('+','.join(ns)+')\n'+''.join(spans[x] for x in ns)).encode()
  c=assemble_program(raw);assert {x['name']:x for x in c.as_dict()['functions']}=={x:funcs[x] for x in ns}
  return raw,c
 def timing(fn,*args,**kw):
  t=time.process_time_ns();w=time.monotonic_ns();v=fn(*args,**kw)
  return v,{'cpu_ns':time.process_time_ns()-t,'wall_ns':time.monotonic_ns()-w}
 affine=a.repo/'tests/fixtures/hia_x64_scaled_affine';branch=a.repo/'tests/fixtures/hia_x64_acyclic_branch'
 frozen=json.loads((affine/'selected.plan.json').read_bytes());orig_affine=assemble_program((affine/'affine.hepta').read_bytes());assert {f['name']:f for f in orig_affine.as_dict()['functions']}['affine17']==funcs['affine17']
 araw,ac=source(['sum_2','affine17'],'selected_scalar_comparison')
 ap={'schema':frozen['schema'],'core_sha256':ac.sha256,'functions':{'affine17':frozen['functions']['affine17'],'sum_2':[{'op':'lea_scaled64','dst':'rax','base':'rdi','index':'rsi','scale':1},{'op':'ret'}]}}
 braw=(branch/'branch.hepta').read_bytes();bc=assemble_program(braw);assert bc.as_dict()['functions']==[funcs['branch_mix']]
 rows={}
 for label,sraw,c,plan,build,check in [
 ('affine',araw,ac,canon(ap),build_x64_scaled_affine_object,validate_x64_scaled_affine_object),
 ('cmov',braw,bc,(branch/'cmov.plan.json').read_bytes(),build_x64_acyclic_branch_object,validate_x64_acyclic_branch_object),
 ('branch',braw,bc,(branch/'branch.plan.json').read_bytes(),build_x64_acyclic_branch_object,validate_x64_acyclic_branch_object)]:
  rec(out/(label+'.hepta'),sraw);rec(out/(label+'.plan.json'),plan)
  dest=out/(label+'.o');r,t=timing(build,c,dest,machine_plan=plan)
  assert r['ok'] and not r['execution_authorized'] and not Path(dest).is_symlink()
  obj=dest.read_bytes();assert sha(obj)==r['object_sha256']
  i,it=timing(check,c.canonical_bytes,obj);assert i['ok'] and not i['execution_authorized'] and i['object_sha256']==sha(obj)
  entries=tuple(f['name'] for f in c.as_dict()['functions']);txt,bind=bind_x64_leaf_module_object(obj,entries)
  bad=bytearray(obj);pos=obj.find(txt);assert pos>=0 and obj.count(txt)==1;bad[pos]=0xcc
  refusal=check(c.canonical_bytes,bytes(bad));assert refusal['ok'] is False
  obs=[ob for e in i.get('entries',[]) for ob in e['obligations']] if 'entries' in i else i['obligations']
  rows[label]={'source_sha256':sha(sraw),'canonical_core_sha256':c.sha256,'plan_sha256':sha(plan),'object_sha256':sha(obj),'object_bytes':len(obj),'text_bytes':len(txt),'text_sha256':sha(txt),'entries':bind['exports'],'obligations':[{'name':o['name'],'expected':o['expected'],'actual':o['actual'],'smt_sha256':o.get('smt_sha256',o.get('sha256'))} for o in obs],'build_and_proof_timing':t,'independent_proof_timing':it,'mutant_refused':True,'production_activated':False,'execution_authorized':False}
  assert all(o['expected']==o['actual'] for o in obs)
 refusals=[]
 for name in ('sum_8','edge_swap'):
  raw,c=source([name],name+'_scope_probe');rec(out/(name+'-scope.hepta'),raw)
  for profile,build,plan in [
   ('affine',build_x64_scaled_affine_object,{'schema':ap['schema'],'core_sha256':c.sha256,'functions':{name:[{'op':'ret'}]}}),
   ('branch',build_x64_acyclic_branch_object,{'schema':json.loads((branch/'cmov.plan.json').read_bytes())['schema'],'core_sha256':c.sha256,'instructions':[{'op':'ret'}]})]:
   dest=out/(name+'-'+profile+'-must-not-publish.o');rec(out/(name+'-'+profile+'-scope.plan.json'),canon(plan))
   try:build(c,dest,machine_plan=canon(plan))
   except ValueError as e:refusals.append({'name':name,'profile':profile,'reason':str(e),'source_sha256':sha(raw),'core_sha256':c.sha256,'output_absent':not dest.exists(),'scope_probe_not_candidate':True})
   else:raise AssertionError('unexpected scope acceptance')
   assert not dest.exists()
 rec(out/'qualification.json',canon({'source_sha256':sha(stock),'canonical_core_sha256':core.sha256,'exact_stock_function_bodies':True,'rows':rows,'refusals':refusals,'source_only_direct_selected_profiles':True,'native_selfhost':False,'production_activated':False}))
if __name__=='__main__':main()
