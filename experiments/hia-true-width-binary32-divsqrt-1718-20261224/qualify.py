"""Qualify true-width FP32 division/sqrt and detached full nonfused profile on exact stock HIA."""
import argparse,ctypes,gzip,hashlib,json,random,shutil,struct,subprocess,sys
from pathlib import Path
from numeric import CORE,TREE,PROFILE,TYPES,OPS,parse,lower,Refuse,require,sha,git
from raw import construct,PRIOR,PRIOR_SOURCE_SHA,PRIOR_CORE_SHA
from oracle import exact,pairs,SIGN,INF,ONE,MASK
from proof import prove
HERE=Path(__file__).resolve().parent

def pin(b):return {'bytes':len(b),'sha256':sha(b)}
def run(cmd,**kw):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,timeout=90,**kw);require(p.returncode==0,'command failure '+p.stderr.decode(errors='replace')[-1200:]);return p.stdout

def fixtures():
 for typ,(carrier,n) in TYPES.items():
  for op in OPS:
   params=['a'] if op=='sqrt' else ['a','b'];yield typ+'_'+op,typ,params,{},[('r',op,*params[::-1])]
  yield typ+'_chain',typ,['a','b','c'],{},[('p','mul','a','b'),('q','add','p','c'),('d','sub','q','a'),('t','div','d','b'),('r','sqrt','t')]
  yield typ+'_literal',typ,[],{'a':(SIGN,INF)[:n],'b':(ONE,0)[:n]},[('p','div','a','b'),('r','sqrt','p')]
  yield typ+'_mixed',typ,['a'],{'b':(ONE,SIGN)[:n]},[('p','div','a','b'),('r','sqrt','p')]
def source(typ,params,literals,ops):
 carrier,n=TYPES[typ];rows=[PROFILE+' '+typ,'fn entry('+','.join(p+':'+carrier for p in params)+') -> '+carrier];names={}
 for p in params:names[p]='v_'+p;rows.append(f'  v_{p}:{typ} = fp.from_bits({p})')
 for k,v in literals.items():names[k]='v_'+k;rows.append(f'  v_{k}:{typ} = fp.const_bits('+','.join(f'0x{x:08x}' for x in v)+')')
 for d,op,*args in ops:names[d]='v_'+d;rows.append(f'  v_{d}:{typ} = fp.{op}.rne('+','.join(names[x] for x in args)+')')
 rows += [f'  bits:{carrier} = fp.to_bits({names[ops[-1][0]]})','  ret(bits)','end'];return ('\n'.join(rows)+'\n').encode()
def carrier(v):return v[0] if len(v)==1 else v[0]|(v[1]<<32)
def cases(typ,params,label,rng):
 n=TYPES[typ][1];e=[0,SIGN,1,SIGN|1,0x7fffff,0x800000,ONE-1,ONE,ONE+1,INF-1,INF,INF|SIGN,INF+1,INF|(1<<22),ONE|SIGN];rows=[]
 if not params:return [{}]
 for i in range(384):rows.append({p:tuple(e[(i//len(e)+i*(j+1)+lane*7+j*3)%len(e)] if i<180 else rng.getrandbits(32) for lane in range(n)) for j,p in enumerate(params)})
 if label.endswith('_chain'):rows.append({p:(v,)*(n) for p,v in zip(params,(ONE+1,ONE-2,SIGN|ONE))})
 return rows

def expected(typ,params,literals,ops,values):
 n=TYPES[typ][1];env={**values,**literals}
 for d,op,*args in ops:env[d]=tuple(exact(op,*(env[x][j] for x in args)) for j in range(n))
 return carrier(env[ops[-1][0]])

def symbolic(z,typ,params,literals,ops,checked):
 n=TYPES[typ][1];B=z.BitVecSort(32);uf={k:z.Function('fp32_'+k,*([B]*(OPS[k][0]+1))) for k in OPS};raw={p:[z.BitVec(p+'_'+str(i),32) for i in range(n)] for p in params};env={**raw,**{p:[z.BitVecVal(x,32) for x in v] for p,v in literals.items()}}
 for d,op,*args in ops:env[d]=[uf[op](*(env[x][j] for x in args)) for j in range(n)]
 def pack(v):return v[0] if n==1 else z.Concat(v[1],v[0])
 want=pack(env[ops[-1][0]]);fn=next(f for f in checked.as_dict()['functions'] if f['name']=='typed_entry0');blk=fn['blocks'][0];flat=[pack(raw[p]) for p in params]
 def cast(v,w):return z.ZeroExt(w-v.size(),v) if w>v.size() else z.Extract(w-1,0,v) if w<v.size() else v
 def evaluate(mut=None):
  values=dict(zip([p['name'] for p in blk['params']],flat));calls=0
  for x in blk['ops']:
   a=[values[v] for v in x['args']];op=x['op'];at=x['attrs'];d=x['out'][0];w=int(d['type'][1:]);name=d['name']
   if op=='const':v=z.BitVecVal(at['value'],w)
   elif op=='int.cast':require(at=={'mode':'wrap'},'cast mode');v=cast(a[0],w)
   elif op=='call':
    target=at['function'];key=next(k for k in OPS if target==('' if n==1 else 'packed_')+OPS[k][1]);calls+=1
    if mut=='skip_first' and calls==1:v=a[0]
    elif n==1:v=z.ZeroExt(32,uf[key](*(z.Extract(31,0,q) for q in a)))
    else:
     low=uf[key](*(z.Extract(31,0,q) for q in a));high=uf[key](*(z.Extract(63,32,q) for q in a));v=z.Concat(low,high) if mut=='swap_lanes' and calls==1 else z.Concat(high,low)
   else:raise ValueError('unexpected wrapper op')
   values[name]=v
  require(calls==len(ops),'actual arithmetic call count');return values[blk['term']['values'][0]]
 sol=z.Solver();sol.add(evaluate()!=want);require(sol.check()==z.unsat,'actual typed DAG routing');proof={'actual':'unsat','smt2_sha256':sha(sol.to_smt2().encode())};mutants=[]
 for k in ['skip_first']+(['swap_lanes'] if n==2 else []):
  sol=z.Solver();sol.add(evaluate(k)!=want);require(sol.check()==z.sat,'typed DAG mutant');mutants.append({'mutant':k,'actual':'sat'})
 return proof,mutants

def main():
 p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path,required=True);p.add_argument('--z3-package',type=Path,required=True);p.add_argument('--rustc',type=Path,required=True);p.add_argument('--prior',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();core=a.hepta.resolve();out=a.output.resolve();require(not out.exists() and not out.is_relative_to(core) and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)),'fresh disk floor');require(git(core,'rev-parse','HEAD').decode().strip()==CORE and git(core,'rev-parse','HEAD^{tree}').decode().strip()==TREE and not git(core,'status','--short'),'exact clean stock');out.mkdir(mode=0o700);sys.path[:0]=[str(core),str(a.z3_package.resolve())]
 import z3 as z
 from hepta.hia_agent_assembly import assemble_program
 from hepta.hia_program_runtime import execute_program
 from hepta.hia_program_native import emit_program_machine,compile_program_machine
 from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
 from tools.check_hia_agent_schema_sources import _require_source_scope
 _require_source_scope();require(z.get_version_string()=='4.15.4','exact solver');prior=a.prior.resolve();base=(prior/'binary32_nonfused.hepta').read_bytes();prraw=gzip.decompress((prior/'actual/PUBLIC_REPORT.json.gz').read_bytes());require(sha(prraw)=='d73e0c88751c23e929300405bec073844aaaf8019fefda7aa822ecc14fe1a4eb','exact prior raw qualification receipt');raw,checked=construct(base);require(raw==(HERE/'binary32_full.hepta').read_bytes(),'exact authored raw source reproduction');special=prove(z,checked);print('PROOFS',len(special['actual_UNSAT']),special['full_FP32_actual_source_queries'],flush=True)
 rows=pairs();inp=b''.join(struct.pack('<2I',*v) for v in rows);wanted=b''.join(struct.pack('<3I',exact('div',*v),exact('sqrt',v[0]),exact('sqrt',v[1])) for v in rows);rust=out/'reference_rust';cpp=out/'reference_cpp';run([a.rustc.resolve(),'--edition=2024','-C','opt-level=2',HERE/'reference.rs','-o',rust]);run(['g++','-std=c++20','-O2','-fno-fast-math','-ffp-contract=off',HERE/'reference.cpp','-o',cpp]);require(run([rust],input=inp)==wanted==run([cpp],input=inp),'independent direct Rust/C++ FP32 references versus integer oracle')
 def native(program,label):
  im=emit_program_machine(program);obj=out/(label+'.o');so=out/(label+'.so');log=[];r=compile_program_machine(im,program=program,output=obj,kind='object',linker='/missing/no-linker',command_log=log,timeout_seconds=20);require(not log and obj.read_bytes()==im.object_bytes and r['claims']['direct_machine_code'] and not r['claims']['assembler_used'],'direct object');compile_program_machine(im,program=program,output=so,kind='shared',linker='ld',command_log=[],timeout_seconds=20);arm=emit_program_aarch64_direct(program);require(arm.object_bytes[:4]==b'\x7fELF' and int.from_bytes(arm.object_bytes[18:20],'little')==183,'A64 object');return ctypes.CDLL(str(so)),{'x64_object':pin(im.object_bytes),'x64_shared':pin(so.read_bytes()),'a64_object':{**pin(arm.object_bytes),'executed':False}}
 dll,raw_artifacts=native(checked,'raw');n=len(rows);raw_funcs={};trace=hashlib.sha256();vmraw=0
 for op in ('div','sqrt'):
  for prefix in ('','packed_'):
   f=getattr(dll,prefix+'binary32_'+op+'_bits');f.argtypes=[ctypes.c_uint64]*(1 if op=='sqrt' else 2);f.restype=ctypes.c_uint64;raw_funcs[prefix+op]=f
 for i,(x,y) in enumerate(rows):
  xx,yy=rows[(i*17+73)%n];packed=(x|(xx<<32),y|(yy<<32));
  for op in ('div','sqrt'):
   arity=1 if op=='sqrt' else 2;sc=[x,y][:arity];sp=list(packed)[:arity];a0=exact(op,*sc);a1=exact(op,*[xx,yy][:arity]);dirty=[x|0xaff1357900000000,y|0x8de2468a00000000][:arity];v=raw_funcs[op](*dirty);w=raw_funcs['packed_'+op](*sp);require(v==a0 and w==a0|(a1<<32),'actual raw FP32 scalar/packed input/output');trace.update(struct.pack('<4Q',x,y,v,w));
   if i<8 or i%1021==0:
    for prefix,args,expected_v in [('',sc,a0),('packed_',sp,a0|(a1<<32))]:
     r=execute_program(checked,prefix+'binary32_'+op+'_bits',args);require(r['status']=='returned' and r['result']==expected_v,'raw VM FP32');vmraw+=1
 print('RAW',n,n*4,vmraw,flush=True)
 rng=random.Random(0x46503332444147);reports={};negative={};stock={}
 for label,typ,params,literals,ops in fixtures():
  src=source(typ,params,literals,ops);ast,g,program,meta=lower(core,src,base);proof,mut=symbolic(z,typ,params,literals,ops,program);require(ast['arithmetic_count']==len(ops) and all(0<=x['typed_span'][0]<x['typed_span'][1]<len(src) for x in meta['source_map']),'source map');dll,art=native(program,label);f=dll.typed_entry0;word=ctypes.c_uint32 if typ=='f32' else ctypes.c_uint64;f.argtypes=[word]*len(params);f.restype=word;inputs=cases(typ,params,label,rng);trace2=hashlib.sha256();vm=0
  for i,values in enumerate(inputs):
   flat=[carrier(values[p]) for p in params];want=expected(typ,params,literals,ops,values);got=f(*flat);require(got==want,'detached native FP32');trace2.update(json.dumps([flat,[want]]).encode()+b'\n')
   if i<24 or i%67==0:
    r=execute_program(program,'typed_entry0',flat);require(r['status']=='returned' and r['result']==want,'detached FP32 VM');vm+=1
  reports[label]={'source':src.decode(),'projection':meta,'symbolic_DAG':proof,'symbolic_mutants':mut,'actual_logical_rows':len(inputs),'actual_native_calls':len(inputs),'actual_VM_calls':vm,'trace_sha256':trace2.hexdigest(),**art};print(label,len(inputs),vm,len(mut),flush=True)
 base=source(*next(fixtures())[1:]);bad={'wrong_profile':base.replace(b'.v1',b'Xv1'),'wrong_type':base.replace(b' f32\n',b' f64\n'),'unsupported_rem':base.replace(b'add.rne',b'rem.rne'),'invalid_sqrt_arity':base.replace(b'add.rne',b'sqrt.rne'),'unsupported_fma':base.replace(b'add.rne',b'fma.rne'),'wrong_rounding':base.replace(b'.rne',b'.rtz'),'wrong_arity':base.replace(b'(v_b,v_a)',b'(v_b)'),'unknown_value':base.replace(b'(v_b,v_a)',b'(v_b,v_x)'),'wrong_result':base.replace(b'v_r:f32',b'v_r:f64'),'wrong_return':base.replace(b'ret(bits)',b'ret(a)'),'decimal_literal':base.replace(b'from_bits(a)',b'const_bits(1.0)'),'wide_literal':base.replace(b'from_bits(a)',b'const_bits(0x0000000000000000)'),'short_literal':base.replace(b'from_bits(a)',b'const_bits(0x0001)'),'CRLF':base.replace(b'\n',b'\r\n'),'extra_line':base+b'\n'}
 for k,v in bad.items():
  try:parse(v)
  except Refuse as e:negative[k]=str(e)
  else:raise ValueError('detached unexpectedly accepted '+k)
 for typ in ('f32','f64','vec2f32','vec2f64','vec4f32'):
  src=f'hia-asm.v2 hepta.hia.program.v9 fp_probe\nexports(entry)\nfn entry(x:{typ}) -> ({typ}) effects() entry(start)\nblock start(*)\n  ret(x)\nend\n';
  try:assemble_program(src)
  except ValueError as e:require('E_HIA_TYPE' in str(e),'stock type refusal');stock[typ]=str(e)
  else:raise ValueError('stock type admitted')
 _require_source_scope();require(not git(core,'status','--short'),'stock clean');p={'status':'TRUE_WIDTH_BINARY32_DIV_SQRT_AND_DETACHED_ACTUAL_PASS','core':CORE,'tree':TREE,'prior_raw_commit':PRIOR,'prior_raw_source':PRIOR_SOURCE_SHA,'prior_raw_core':PRIOR_CORE_SHA,'prior_raw_actual_report':pin(prraw),'raw_source':pin(raw),'raw_core':pin(checked.canonical_bytes),'digit_and_rounding_proof':special,'raw_rows':n,'actual_raw_x64_calls':n*4,'actual_raw_VM_calls':vmraw,'raw_trace_sha256':trace.hexdigest(),'raw_artifacts':raw_artifacts,'actual_Rust_CXX_input':pin(inp),'actual_Rust_CXX_expected':pin(wanted),'reference_Rust':pin(rust.read_bytes()),'reference_CXX':pin(cpp.read_bytes()),'typed_logical_rows':sum(x['actual_logical_rows'] for x in reports.values()),'typed_native_calls':sum(x['actual_native_calls'] for x in reports.values()),'typed_VM_calls':sum(x['actual_VM_calls'] for x in reports.values()),'typed_symbolic_proofs':len(reports),'typed_symbolic_mutants':sum(len(x['symbolic_mutants']) for x in reports.values()),'typed_negative_controls':negative,'ordinary_type_refusals':stock,'reports':reports};raw=(json.dumps(p,sort_keys=True,indent=2)+'\n').encode();require(b'/workspace/' not in raw,'private path');(out/'PUBLIC_REPORT.json.gz').write_bytes(gzip.compress(raw,mtime=0));print('PASS',p['actual_raw_x64_calls'],p['typed_logical_rows'],p['typed_native_calls'],p['typed_VM_calls'],p['typed_symbolic_proofs'],p['typed_symbolic_mutants'],len(negative),sha(raw),flush=True)
if __name__=='__main__':main()
