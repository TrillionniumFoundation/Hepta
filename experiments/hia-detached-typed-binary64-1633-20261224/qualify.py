"""Actual stock source/VM/direct native and conditional symbolic routing qualification."""
import argparse,ctypes,gzip,hashlib,importlib.util,json,random,shutil,sys
from pathlib import Path
from numeric import CORE,TREE,PROFILE,KERNEL_REF,PREFIX,KERNEL_HASH,KERNEL_CORE_HASH,TYPES,OPS,Refuse,require,sha,git,parse,lower
HERE=Path(__file__).resolve().parent
S=1<<63;INF=0x7ff0000000000000;ONE=0x3ff0000000000000
PRIOR={
 'add_sub':('28a9dccc03e08b52e19c42bedc703e229663528f','hia-binary64-add-sub-bits-1549-20261224','binary64_add_sub.hepta','qualify_add_sub.py','ACTUAL_ADD_SUB_REPORT.json.gz'),
 'mul':('e35eddd4fd8b995a3e5c1215ae3a1ad88db4ec0c','hia-binary64-mul-bits-1549-20261224','binary64_mul.hepta','qualify_mul.py','ACTUAL_MUL_REPORT.json.gz'),
 'div':('ce517c09735437bd1db844a2fd83d29814cd6d8f','hia-binary64-div-bits-1549-20261224','binary64_div.hepta','qualify_div.py','ACTUAL_DIV_REPORT.json.gz'),
 'sqrt':('102d0f877c972e62794139859ed93f3a3776cb49','hia-binary64-sqrt-bits-1549-20261224','binary64_sqrt.hepta','qualify_sqrt.py','ACTUAL_SQRT_REPORT.json.gz')}
def pin(b):return {'bytes':len(b),'sha256':sha(b)}
def module(core,ref,path,expected,out,name):
 raw=git(core,'show',ref+':'+path);require(pin(raw)==expected,'exact prior independent oracle');p=out/(name+'.py');p.write_bytes(raw);s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def prior_references(core,out):
 from hepta.hia_agent_assembly import assemble_program
 raw=git(core,'show',KERNEL_REF+':'+PREFIX+'PUBLIC_SUMMARY.json');require(sha(raw)=='013359afbe0fb0603a7cbcd8c202002da25518dba7aaf9dfaac1226b0f9ed4dd','exact coalesced actual summary');p=json.loads(raw);require(p['actual_verified_core']['sha256']==KERNEL_CORE_HASH and p['actual_source']['sha256']==KERNEL_HASH and p['actual_prior_scalar_calls_total']==1447002,'exact previous qualification');kc=assemble_program(git(core,'show',KERNEL_REF+':'+PREFIX+'binary64_coalesced.hepta'));old={f['name']:f for f in kc.as_dict()['functions']};verified=set();refs={};records={}
 for k,(r,prefix,src,oracle,receipt) in PRIOR.items():
  loc='experiments/'+prefix+'/';v=p['actual_prior_full_dataset_replay'][k];b=git(core,'show',r+':'+loc+src);require(pin(b)==v['prior_source'],'exact original source');prior=assemble_program(b)
  for f in prior.as_dict()['functions']:
   require(old.get(f['name'])==f,'original arithmetic body canonical identity');verified.add(f['name'])
  report=gzip.decompress(git(core,'show',r+':'+loc+receipt));require(pin(report)==v['prior_raw_report'] and json.loads(report)['source']==pin(b),'historical arithmetic receipt identity');refs[k]=module(core,r,loc+oracle,v['prior_qualifier'],out,k+'_oracle');records[k]={'exact_commit':r,'source':pin(b),'historical_report':pin(report),'oracle':v['prior_qualifier'],'historical_native_calls':v['prior_native_scalar_calls']}
 require(len(verified)==15,'original 15 canonical functions');fma=module(core,'46c60c95702f0605181da25d89a682e0da592b7c','experiments/hia-binary64-fma-pure-bits-1549-20261224/oracle.py',{'bytes':2838,'sha256':'2211418c29cccb64f7a6d080aace12045c75a6229c9af13029cb030e27123fd8'},out,'fused_oracle');return refs,fma,{'coalesced_actual_summary':pin(raw),'exact_original_functions':sorted(verified),'records':records}

def fixture_specs():
 # Expected DAG descriptor is independent of the detached parser; source text is composed from it once.
 for typ,(carrier,lanes) in TYPES.items():
  lit=(ONE+1,INF)[:lanes];lit2=(ONE-1,0)[:lanes];neg=(S|ONE,S)[:lanes]
  for op in OPS:
   params=['a'] if op=='sqrt' else ['a','b'];ops=[('r',op,*(params[::-1] if op!='sqrt' else params))];yield typ+'_'+op,typ,params,{},ops
  chain=[('p','mul','a','b'),('s','add','p','c'),('d','sub','s','a'),('q','div','d','b'),('r','sqrt','q')];yield typ+'_chain',typ,['a','b','c'],{},chain
  yield typ+'_nonfused',typ,['a','b','c'],{},[('p','mul','a','b'),('r','add','p','c')]
  yield typ+'_literal',typ,[],{'a':lit,'b':lit2,'c':neg},[('p','mul','a','b'),('r','add','p','c')]
  yield typ+'_mixed',typ,['a'],{'b':lit,'c':neg},[('p','add','a','b'),('q','div','p','c'),('r','sqrt','q')]
def fixture_source(typ,params,literals,ops):
 carrier,_=TYPES[typ];lines=[PROFILE+' '+typ,'fn entry('+','.join(p+':'+carrier for p in params)+') -> '+carrier];alias={}
 for p in params:alias[p]='v_'+p;lines.append(f'  v_{p}:{typ} = fp.from_bits({p})')
 for k,vals in literals.items():alias[k]='v_'+k;lines.append(f'  v_{k}:{typ} = fp.const_bits('+','.join(f'0x{x:016x}' for x in vals)+')')
 for dst,op,*args in ops:alias[dst]='v_'+dst;lines.append(f'  v_{dst}:{typ} = fp.{op}.rne('+','.join(alias[x] for x in args)+')')
 lines+=[f'  bits:{carrier} = fp.to_bits({alias[ops[-1][0]]})','  ret(bits)','end'];return ('\n'.join(lines)+'\n').encode()
def expected(refs,params,literals,ops,values,lanes):
 env={**values,**literals}
 for dst,op,*args in ops:
  fun=refs['add_sub'].oracle if op in ('add','sub') else refs[op].oracle
  def call(xs):return fun(xs[0],xs[1]^S) if op=='sub' else fun(*xs)
  env[dst]=tuple(call([env[x][i] for x in args]) for i in range(lanes))
 return list(env[ops[-1][0]])
def cases(typ,params,label,rng):
 lanes=TYPES[typ][1];edges=[0,S,1,S|1,(1<<52)-1,1<<52,ONE-1,ONE,ONE+1,INF-1,INF,INF|S,INF+1,INF|(1<<51),ONE|S]
 if not params:return [{}]
 rows=[]
 for i in range(384):
  rows.append({p:tuple(edges[(i//len(edges)+i*(j+1)+lane*7+j*3)%len(edges)] if i<180 else rng.getrandbits(64) for lane in range(lanes)) for j,p in enumerate(params)})
 if label.endswith('_nonfused'):
  # Known cancellation where a rounded multiplication plus add differs from one true FMA.
  rows += [{p:tuple(t if lane==0 else (ONE if p!='c' else 0) for lane in range(lanes)) for p,t in zip(params,(ONE+1,ONE-2,S|ONE))}]
 return rows

def symbolic(z,typ,params,literals,ops,checked,meta):
 lanes=TYPES[typ][1];B=z.BitVecSort(64);uf={k:z.Function('numeric_'+k,*([B]*(n+1))) for k,(n,_) in OPS.items()};raw={p:[z.BitVec(p+'_'+str(i),64) for i in range(lanes)] for p in params};want={**raw,**{p:[z.BitVecVal(x,64) for x in v] for p,v in literals.items()}};flat=[v for p in params for v in raw[p]]
 for dst,op,*args in ops:want[dst]=[uf[op](*(want[v][i] for v in args)) for i in range(lanes)]
 functions={f['name']:f for f in checked.as_dict()['functions']};reverse={v[1]:k for k,v in OPS.items()};proofs=[];mutants=[]
 def evaluate(fn,lane,mut=None):
  block=fn['blocks'][0];require(len(fn['blocks'])==1 and len(block['params'])==len(flat),'actual wrapper shape');inp=flat[:]
  if mut=='wrong_lane':inp=[raw[p][1-i] for p in params for i in range(2)]
  env=dict(zip((p['name'] for p in block['params']),inp));nc=0
  for op in block['ops']:
   a=[env[x] for x in op['args']];attrs=op['attrs'];name=op['op'];d=op['out'][0];require(d['type']=='u64','actual raw result type')
   if name=='const':v=z.BitVecVal(attrs['value'],64)
   elif name=='call':
    key=reverse[attrs['function']];require(len(a)==OPS[key][0],'actual call arity');nc+=1
    if mut=='skip_first' and nc==1:v=a[0]
    else:v=uf[key](*a)
   else:raise ValueError('unexpected Core operation')
   env[d['name']]=v
  require(nc==len(ops) and block['term']['op']=='ret','exact call count and return');return env[block['term']['values'][0]]
 for lane,e in enumerate(meta['exports']):
  v=evaluate(functions[e],lane);s=z.Solver();s.add(v!=want[ops[-1][0]][lane]);require(s.check()==z.unsat,'actual DAG/constant/lane symbolic identity');proofs.append({'export':e,'result':'unsat','smt2_sha256':sha(s.to_smt2().encode())})
  for mutation in ['skip_first']+(['wrong_lane'] if lanes==2 and params else []):
   s=z.Solver();s.add(evaluate(functions[e],lane,mutation)!=want[ops[-1][0]][lane]);require(s.check()==z.sat,'actual DAG mutation distinguished');mutants.append({'export':e,'mutation':mutation,'result':'sat'})
 return proofs,mutants

def main():
 p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path,required=True);p.add_argument('--z3-package',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();core=a.hepta.resolve();out=a.output.resolve();require(not out.exists() and not out.is_relative_to(core) and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)),'fresh disk floor');require(git(core,'rev-parse','HEAD').decode().strip()==CORE and git(core,'rev-parse','HEAD^{tree}').decode().strip()==TREE and not git(core,'status','--short'),'exact clean stock source');out.mkdir(mode=0o700);sys.path[:0]=[str(core),str(a.z3_package.resolve())]
 import z3 as z
 from hepta.hia_agent_assembly import assemble_program
 from hepta.hia_program_runtime import execute_program
 from hepta.hia_program_native import emit_program_machine,compile_program_machine
 from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
 from tools.check_hia_agent_schema_sources import _require_source_scope
 _require_source_scope();require(z.get_version_string()=='4.15.4','exact solver');refs,fma,prior=prior_references(core,out);rng=random.Random(0x4e554d414c3634);reports={};witnesses=[];negative={};stock={}
 for label,typ,params,literals,ops in fixture_specs():
  source=fixture_source(typ,params,literals,ops);parsed,g,checked,meta=lower(core,source);proofs,mutants=symbolic(z,typ,params,literals,ops,checked,meta);require(parsed['arithmetic_count']==len(ops) and all(0<=x['typed_span'][0]<x['typed_span'][1]<len(source) for x in meta['source_map']),'exact typed map boundaries');lanes=TYPES[typ][1];machine=emit_program_machine(checked);obj=out/(label+'.o');so=out/(label+'.so');log=[];res=compile_program_machine(machine,program=checked,output=obj,kind='object',linker='/missing/no-linker',command_log=log,timeout_seconds=20);require(not log and obj.read_bytes()==machine.object_bytes and res['claims']['direct_machine_code'] and not res['claims']['assembler_used'],'actual direct object');compile_program_machine(machine,program=checked,output=so,kind='shared',linker='ld',command_log=[],timeout_seconds=20);arm=emit_program_aarch64_direct(checked);require(arm.object_bytes[:4]==b'\x7fELF' and int.from_bytes(arm.object_bytes[18:20],'little')==183,'actual A64 object');dll=ctypes.CDLL(str(so));fns=[]
  for e in meta['exports']:
   f=getattr(dll,e);f.argtypes=[ctypes.c_uint64]*(len(params)*lanes);f.restype=ctypes.c_uint64;fns.append(f)
  rows=cases(typ,params,label,rng);trace=hashlib.sha256();vm=0
  for i,values in enumerate(rows):
   want=expected(refs,params,literals,ops,values,lanes);flat=[v for p in params for v in values[p]];got=[f(*flat) for f in fns];require(got==want,'actual x64 versus independent exact arithmetic '+label);trace.update(json.dumps([flat,want]).encode()+b'\n')
   if i<24 or i%67==0:
    vv=[execute_program(checked,e,flat) for e in meta['exports']];require(all(q['status']=='returned' for q in vv) and [q['result'] for q in vv]==want,'stock VM versus independent exact arithmetic');vm+=lanes
   if label.endswith('_nonfused'):
    for j in range(lanes):
     fused=fma.oracle(*(values[p][j] for p in params))
     if fused!=want[j] and len(witnesses)<20:witnesses.append({'fixture':label,'row':i,'lane':j,'args':[values[p][j] for p in params],'actual_separate':got[j],'independent_fused':fused})
  reports[label]={'source':source.decode(),'projection':meta,'actual_core_arithmetic_calls_per_lane':len(ops),'symbolic_DAG_proofs':proofs,'symbolic_mutants':mutants,'actual_logical_rows':len(rows),'actual_native_calls':len(rows)*lanes,'actual_VM_calls':vm,'trace_sha256':trace.hexdigest(),'x64_object':pin(machine.object_bytes),'x64_shared':pin(so.read_bytes()),'a64_object':{**pin(arm.object_bytes),'executed':False}};print(label,len(rows),len(proofs),len(mutants),flush=True)
 require({x['fixture'] for x in witnesses}=={'f64_nonfused','vec2f64_nonfused'},'actual nonfused witness each profile')
 base=fixture_source(*next(fixture_specs())[1:]);bad={'wrong_version':base.replace(b'.v1',b'Xv1'),'wrong_type':base.replace(b' f64\n',b' f32\n'),'wrong_carrier':base.replace(b'bits64',b'bits2x64',1),'fma_not_admitted':base.replace(b'add.rne',b'fma.rne'),'wrong_rounding':base.replace(b'.rne',b'.rtz'),'operand_arity':base.replace(b'(v_b,v_a)',b'(v_b)'),'unknown_operand':base.replace(b'(v_b,v_a)',b'(v_b,v_missing)'),'typed_result_mismatch':base.replace(b'v_r:f64',b'v_r:vec2f64'),'from_bits_type':base.replace(b'from_bits(a)',b'from_bits(v_b)'),'dead_extra':base.replace(b'  ret(bits)',b'  v_unused:f64 = fp.const_bits(0x0000000000000000)\n  ret(bits)'),'return_bypass':base.replace(b'ret(bits)',b'ret(a)'),'decimal_literal':base.replace(b'from_bits(a)',b'const_bits(1.0)'),'short_hex':base.replace(b'from_bits(a)',b'const_bits(0x00000001)'),'CRLF':base.replace(b'\n',b'\r\n'),'extra_line':base+b'\n','unicode':base.replace(b'entry',b'entr\xc3\xa9')}
 pair=fixture_source(*next(s for s in fixture_specs() if s[0]=='vec2f64_literal')[1:]);bad['pair_missing_lane']=pair.replace(b'0x3ff0000000000001,0x7ff0000000000000',b'0x3ff0000000000001');chain=fixture_source(*next(s for s in fixture_specs() if s[0]=='f64_chain')[1:]);bad['sixth_arithmetic']=chain.replace(b'  bits:bits64 = fp.to_bits(v_r)',b'  v_more:f64 = fp.sqrt.rne(v_r)\n  bits:bits64 = fp.to_bits(v_more)')
 for k,b in bad.items():
  try:parse(b)
  except Refuse as e:negative[k]=str(e)
  else:raise ValueError('detached source unexpectedly accepted '+k)
 for typ in ('f32','f64','vec2f32','vec2f64','vec4f32'):
  s=f'hia-asm.v2 hepta.hia.program.v9 fp_probe\nexports(entry)\nfn entry(x:{typ}) -> ({typ}) effects() entry(start)\nblock start(*)\n  ret(x)\nend\n'
  try:assemble_program(s)
  except ValueError as e:require('E_HIA_TYPE' in str(e),'old ordinary refusal');stock[typ]=str(e)
  else:raise ValueError('ordinary type admitted')
 _require_source_scope();require(not git(core,'status','--short'),'stock source unchanged');p={'status':'DETACHED_TYPED_BINARY64_NONFUSED_ACTUAL_PASS','core':CORE,'tree':TREE,'coalesced_prior':prior,'scope':'Bounded detached f64/vec2f64 five selected rounded operations, raw private ABI only. A64 emits but is not executed in this receipt; no full FP proof or ordinary admission. Symbolic DAG assumes exact prior kernel semantics.','logical_rows':sum(x['actual_logical_rows'] for x in reports.values()),'native_calls':sum(x['actual_native_calls'] for x in reports.values()),'VM_calls':sum(x['actual_VM_calls'] for x in reports.values()),'symbolic_proofs':sum(len(x['symbolic_DAG_proofs']) for x in reports.values()),'symbolic_mutants':sum(len(x['symbolic_mutants']) for x in reports.values()),'nonfused_witnesses':witnesses,'negative_controls':negative,'ordinary_type_refusals':stock,'reports':reports};raw=(json.dumps(p,sort_keys=True,indent=2)+'\n').encode();require(b'/workspace/' not in raw,'private paths');(out/'PUBLIC_REPORT.json.gz').write_bytes(gzip.compress(raw,mtime=0));print('PASS',p['logical_rows'],p['native_calls'],p['VM_calls'],p['symbolic_proofs'],p['symbolic_mutants'],len(negative),sha(raw),flush=True)
if __name__=='__main__':main()
