#!/usr/bin/env python3
"""Reconstruct exact prior functions; only the mixed-workload wrapper is new."""
import argparse,hashlib,json,re,subprocess
from pathlib import Path
CORE='50fa70272c8f5528172b644b21d3d5630890e451'
PINS={
 'add_sub':('28a9dccc03e08b52e19c42bedc703e229663528f','hia-binary64-add-sub-bits-1549-20261224','binary64_add_sub.hepta','0262b7e0735dddcc6eb8c9ec1ab066ab5d9207ab414373f9cb81862525c3dd51','qualify_add_sub.py','ACTUAL_ADD_SUB_REPORT.json.gz'),
 'mul':('e35eddd4fd8b995a3e5c1215ae3a1ad88db4ec0c','hia-binary64-mul-bits-1549-20261224','binary64_mul.hepta','269b0caa2404a791460507e144b00d99398db57238f237b8b2abb4a38c848e2d','qualify_mul.py','ACTUAL_MUL_REPORT.json.gz'),
 'div':('ce517c09735437bd1db844a2fd83d29814cd6d8f','hia-binary64-div-bits-1549-20261224','binary64_div.hepta','480aaa641632481544c68c9182970f153801350754a0f19b3b673e7fb7d30f4c','qualify_div.py','ACTUAL_DIV_REPORT.json.gz'),
 'sqrt':('102d0f877c972e62794139859ed93f3a3776cb49','hia-binary64-sqrt-bits-1549-20261224','binary64_sqrt.hepta','f1cacaa422a4a422448a0f569dc55eedefc38d9073ea28af600e570566a22584','qualify_sqrt.py','ACTUAL_SQRT_REPORT.json.gz')}
EXPORTS=('binary64_add_bits','binary64_sub_bits','binary64_mul_bits','binary64_div_bits','binary64_sqrt_bits','binary64_mixed_bits')
HEADER=('hia-asm.v1 hepta.hia.program.v8 binary64_coalesced\nexports('+','.join(EXPORTS)+')\n').encode()
WRAPPER=b'''fn binary64_mixed_bits(a:u64,b:u64,c:u64) -> (u64) effects(trap) entry(start)
block start(a:u64,b:u64,c:u64)
  mag_mask:u64 = const() {"value":9223372036854775807}
  p:u64 = call(a,b) {"function":"binary64_mul_bits"}
  s:u64 = call(p,c) {"function":"binary64_add_bits"}
  d:u64 = call(s,a) {"function":"binary64_sub_bits"}
  q:u64 = call(d,b) {"function":"binary64_div_bits"}
  magnitude:u64 = bit.and(q,mag_mask)
  root:u64 = call(magnitude) {"function":"binary64_sqrt_bits"}
  ret(root)
end
'''
def require(v,why):
 if not v:raise ValueError(why)
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def git(root,*args):return subprocess.check_output(['git','-C',str(root),*args])
def original(root,key,which):
 v=PINS[key];return git(root,'show',v[0]+':experiments/'+v[1]+'/'+v[which])
def generate(root):
 require(git(root,'rev-parse','HEAD').decode().strip()==CORE and not git(root,'status','--short'),'exact clean stock checkout')
 functions={};inventory={};originals={}
 for key,v in PINS.items():
  raw=original(root,key,2);require(pin(raw)['sha256']==v[3],'prior source hash mismatch '+key)
  old={}
  for body in re.findall(rb'(?ms)^fn [a-zA-Z0-9_]+\(.*?^end\n',raw):
   name=body[3:body.index(b'(')].decode();require(name not in old,'duplicate within prior module')
   if name in functions:require(functions[name]==body,'conflicting exact source duplicate '+name)
   else:functions[name]=body
   old[name]=pin(body);inventory.setdefault(name,[]).append(key)
  require(raw==raw[:raw.index(b'fn ')]+b''.join(re.findall(rb'(?ms)^fn [a-zA-Z0-9_]+\(.*?^end\n',raw)),'unclassified prior source bytes')
  originals[key]={'commit':v[0],'source':pin(raw),'functions':old}
 require(len(functions)==15 and set(EXPORTS[:-1])<=functions.keys(),'exact prior unique inventory')
 result=HEADER+b''.join(functions.values())+WRAPPER
 return result,{'schema':'hepta.audit.binary64-coalesced-source.v1','source':pin(result),'exact_prior_sources':originals,'exact_prior_unique_functions':len(functions),'duplicate_body_origins':{n:v for n,v in inventory.items() if len(v)>1},'new_workload_wrapper':pin(WRAPPER),'exports':list(EXPORTS)}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--inventory',type=Path,required=True);a=p.parse_args();require(not a.source.exists() and not a.inventory.exists(),'outputs must be fresh');src,inv=generate(a.hepta.resolve(strict=True));a.source.write_bytes(src);a.inventory.write_text(json.dumps(inv,sort_keys=True,indent=2)+'\n');print(json.dumps({'source':pin(src),'unique':inv['exact_prior_unique_functions'],'duplicates':inv['duplicate_body_origins']},sort_keys=True))
