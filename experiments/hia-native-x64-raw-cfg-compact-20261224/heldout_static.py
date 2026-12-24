"""Check heldout raw parsing and actual new source-derived machine bytes statically."""
from pathlib import Path
import sys,ast,ctypes,json,hashlib,struct
import z3
core,new,old,prior_diamond,prior_loop=map(Path,sys.argv[1:6]);sys.path.insert(0,str(core.resolve()))
from hepta.hia_agent_assembly import assemble_program
M=(1<<64)-1
sha=lambda b:hashlib.sha256(b).hexdigest()
out={}
for n,p in [('diamond',prior_diamond),('loop',prior_loop)]:
 tree=ast.parse((p/'qualify.py').read_text());ns={'z3':z3,'M':M,'struct':struct}
 exec(compile(ast.Module(body=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in {'calc','expected','decode_arm','decode'}],type_ignores=[]),'prior-independent-decoder','exec'),ns)
 def load(path):
  lib=ctypes.CDLL(str(path.resolve()))
  fs=[]
  for name,count in [('raw_step',2),('raw_finish',1),('raw_compile_byte',3)]:
   f=getattr(lib,name);f.argtypes=[ctypes.c_uint64]*count;f.restype=ctypes.c_uint64;fs.append(f)
  return fs
 b=load(old/n/'fused.so');c=load(new/n/'fused.so')
 rows=json.load(open(new/n/'HELDOUT_FIXTURES.json'));v=z3.BitVecs('a b c d' if n=='diamond' else 'a b c',64);checks=[];transition_calls=0
 for row in rows:
  raw=bytes.fromhex(row['source_hex']);assert sha(raw)==row['source_sha256'] and assemble_program(raw).sha256==row['core_sha256']
  state=0
  for byte in raw:
   x=b[0](state,byte);y=c[0](state,byte);assert x==y!=M;state=x;transition_calls+=2
  assert b[1](state)==c[1](state)==row['descriptor']
  for abi in (1,2):
   num=b[2](state,abi,0);assert num==c[2](state,abi,0) and num>0 and num<64
   x=bytes(b[2](state,abi,i) for i in range(1,num+1));y=bytes(c[2](state,abi,i) for i in range(1,num+1));assert x==y and b[2](state,abi,num+1)==c[2](state,abi,num+1)==0xffffffff
   got=ns['decode'](x,v,abi)[0];want=ns['expected'](row['case'],v)
   s=z3.Solver();s.set(timeout=10000);s.add(got!=want);assert s.check()==z3.unsat
   checks.append({'source':row['name'],'abi':abi,'actual_code_hex':x.hex(),'proof_sha256':sha(s.to_smt2().encode())})
 out[n]={'actual_matched_raw_valid_sources':len(rows),'actual_step_calls_across_two_variants':transition_calls,'actual_static_machine_body_proofs':len(checks),'checks':checks,'new_output_target_executed':False}
(new/'HELDOUT_STATIC.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
print({n:{k:v for k,v in r.items() if k!='checks'} for n,r in out.items()})
