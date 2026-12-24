"""Stock Core lowering receipts + independent exact dyadic rows and symbolic ABI routing."""
import argparse,ctypes,gzip,hashlib,importlib.util,json,random,sys
from pathlib import Path
from numeric import CORE,TREE,TYPES,KERNELS,PROFILE,Refuse,parse,lower,git,sha,require
HERE=Path(__file__).resolve().parent

def fixtures():
 for typ,(carrier,w,n) in TYPES.items():
  # Independent descriptor mapping: reordered dynamic, mixed literal, all literal.
  one=0x3f800000 if w==32 else 0x3ff0000000000000;inf=0x7f800000 if w==32 else 0x7ff0000000000000;s=1<<(w-1)
  literal=(one+1,inf)[:n];other=(s|one,0)[:n];third=(one-1,s)[:n]
  for case,names,args in [('permuted',['a','b','c'],['c','a','b']),('mixed',['a','c'],['a',literal,'c']),('literal',[],[literal,other,third])]:
   rows=[f'{PROFILE} {typ}',f'fn entry('+','.join(x+':'+carrier for x in names)+f') -> {carrier}'];ops=[]
   for i,v in enumerate(args):
    vn=f'v{i}';ops.append(vn)
    if isinstance(v,str):rows.append(f'  {vn}:{typ} = fp.from_bits({v})')
    else:rows.append(f'  {vn}:{typ} = fp.const_bits('+','.join(f'0x{k:0{w//4}x}' for k in v)+')')
   rows+=[f'  result:{typ} = fp.fma.rne('+','.join(ops)+')',f'  bits:{carrier} = fp.to_bits(result)','  ret(bits)','end']
   yield typ+'_'+case,typ,names,args,('\n'.join(rows)+'\n').encode()

def carrier(typ,vals):return [vals[0]|(vals[1]<<32)] if typ=='vec2f32' else list(vals)

def load_oracle(core,w,out):
 ref,path,kernel,_=KERNELS[w];raw=git(core,'show',ref+':'+path+'oracle.py');expected={32:'69dae18894186f12d9cdfb2e051abf2b85c0b0e345ceec746a402a35973c2ab8',64:'2211418c29cccb64f7a6d080aace12045c75a6229c9af13029cb030e27123fd8'}[w];require(sha(raw)==expected,'oracle pin');p=out/f'oracle{w}.py';p.write_bytes(raw);spec=importlib.util.spec_from_file_location('oracle'+str(w),p);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 proof=json.loads(gzip.decompress(git(core,'show',ref+':'+path+'ACTUAL_SOURCE_PROOFS.json.gz')));require(proof['source']['sha256']==KERNELS[w][3] and len(proof['actual_UNSAT_queries'])==({32:25,64:24}[w]) and all(r['actual']=='unsat' for r in proof['actual_UNSAT_queries']),'prior proof pin');return mod,{'oracle_sha256':sha(raw),'original_proof_queries':len(proof['actual_UNSAT_queries']),'original_proof_core_sha256':proof['verified_core']['sha256']}

def symbolic(z,typ,names,args,checked,meta):
 _,w,n=TYPES[typ];B=z.BitVecSort(w);uf=z.Function('fma'+str(w),B,B,B,B);params={p:[z.BitVec(p+'_'+str(i),w) for i in range(n)] for p in names};a=[params[v] if isinstance(v,str) else [z.BitVecVal(x,w) for x in v] for v in args]
 want=[uf(*(v[i] for v in a)) for i in range(n)];want=[z.Concat(want[1],want[0])] if typ=='vec2f32' else want
 flat=[q for p in names for q in ([z.Concat(params[p][1],params[p][0])] if typ=='vec2f32' else params[p])];functions={f['name']:f for f in checked.as_dict()['functions']};results=[];mutants=[]
 def cast(x,width):return z.ZeroExt(width-x.size(),x) if width>x.size() else z.Extract(width-1,0,x) if width<x.size() else x
 def evalfn(fn,mut=None):
  block=fn['blocks'][0];require(len(fn['blocks'])==1 and len(block['params'])==len(flat),'actual wrapper shape');env=dict(zip((p['name'] for p in block['params']),flat));nc=0
  for op in block['ops']:
   aa=[env[x] for x in op['args']];attr=op['attrs'];name=op['op'];t=op['out'][0]['type'];width=int(t[1:]);dest=op['out'][0]['name']
   if name=='const':v=z.BitVecVal(attr['value'],width)
   elif name=='int.cast':require(attr=={'mode':'wrap'},'actual exact cast');v=cast(aa[0],width)
   elif name=='call':
    require(attr=={'function':meta['target_kernel']} and len(aa)==3,'actual target call');nc+=1
    if mut=='swap_mul_add':aa[1],aa[2]=aa[2],aa[1]
    if typ=='vec2f32':
     result=[uf(*(z.Extract(31+i*32,0+i*32,x) for x in aa)) for i in range(2)];v=z.Concat(result[1],result[0]) if mut!='swap_result_lanes' else z.Concat(result[0],result[1])
    else:v=cast(uf(*(cast(x,w) for x in aa)),width)
   else:raise ValueError('unexpected actual Core op '+name)
   env[dest]=v
  require(nc==1 and block['term']['op']=='ret','exact one call wrapper');return env[block['term']['values'][0]]
 for i,e in enumerate(meta['exports']):
  actual=evalfn(functions[e]);sol=z.Solver();sol.add(actual!=want[i]);require(sol.check()==z.unsat,'wrapper symbolic lane/argument identity');results.append({'export':e,'result':'unsat','smt2_sha256':sha(sol.to_smt2().encode())})
  if len(names)==3:
   sol=z.Solver();sol.add(evalfn(functions[e],'swap_mul_add')!=want[i]);require(sol.check()==z.sat,'mutant operand swap detected');mutants.append({'export':e,'mutant':'swap_mul_add','result':'sat'})
  if typ=='vec2f32' and names:
   sol=z.Solver();sol.add(evalfn(functions[e],'swap_result_lanes')!=want[i]);require(sol.check()==z.sat,'mutant result lanes detected');mutants.append({'export':e,'mutant':'swap_result_lanes','result':'sat'})
 return results,mutants

def main():
 p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path,required=True);p.add_argument('--z3-package',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();core=a.hepta.resolve();out=a.output.resolve();require(not out.exists() and not out.is_relative_to(core),'fresh output');require(git(core,'rev-parse','HEAD').decode().strip()==CORE and git(core,'rev-parse','HEAD^{tree}').decode().strip()==TREE and not git(core,'status','--short'),'exact clean stock');out.mkdir(mode=0o700);sys.path[:0]=[str(core),str(a.z3_package.resolve())]
 import z3 as z
 from hepta.hia_agent_assembly import assemble_program
 from hepta.hia_program_native import emit_program_machine,compile_program_machine
 from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
 from hepta.hia_program_runtime import execute_program
 from tools.check_hia_agent_schema_sources import _require_source_scope
 _require_source_scope();require(z.get_version_string()=='4.15.4','solver pin');oracles={w:load_oracle(core,w,out) for w in (32,64)};reports={};rawfixtures={};negative={};old={};rng=random.Random(0x5459504544464d41)
 for label,typ,names,args,source in fixtures():
  ast,g,checked,meta=lower(core,source);_,w,n=TYPES[typ];mod,proof=oracles[w];require(meta['original_kernel_core_sha256']==proof['original_proof_core_sha256'],'exact previous proof Core');require(ast['source_sha256']==sha(source) and all(0<=r['typed_span'][0]<r['typed_span'][1]<len(source) and (r['generated_line'] is None or 1<=r['generated_line']<=len(g.splitlines())) for r in meta['source_map']),'mapped spans')
  sym,mut=symbolic(z,typ,names,args,checked,meta);machine=emit_program_machine(checked);obj=out/(label+'.o');so=out/(label+'.so');log=[];rep=compile_program_machine(machine,program=checked,output=obj,kind='object',linker='/missing/no-linker',command_log=log,timeout_seconds=20);require(not log and obj.read_bytes()==machine.object_bytes and rep['claims']['direct_machine_code'] and not rep['claims']['assembler_used'],'actual stock native object');compile_program_machine(machine,program=checked,output=so,kind='shared',linker='ld',command_log=[],timeout_seconds=20);arm=emit_program_aarch64_direct(checked);armbytes=arm.object_bytes;require(armbytes[:4]==b'\x7fELF' and int.from_bytes(armbytes[18:20],'little')==183,'actual A64 object')
  dll=ctypes.CDLL(str(so));cword=ctypes.c_uint32 if typ=='f32' else ctypes.c_uint64;funcs=[]
  for e in meta['exports']:
   fn=getattr(dll,e);fn.argtypes=[cword]*(len(names)*meta['words_per_argument']);fn.restype=cword;funcs.append(fn)
  s=1<<(w-1);inf=0x7f800000 if w==32 else 0x7ff0000000000000;one=0x3f800000 if w==32 else 0x3ff0000000000000;edges=[0,s,1,s|1,one,one+1,one-1,inf-1,inf,s|inf,inf+1,inf|(1<<(22 if w==32 else 51))];inputs=[]
  if names:
   for i in range(512):inputs.append({p:tuple(edges[(i+j*5+k*7)%len(edges)] for k in range(n)) if i<128 else tuple(rng.getrandbits(w) for _ in range(n)) for j,p in enumerate(names)})
  else:inputs=[{}]
  trace=hashlib.sha256();vmcount=0
  for i,values in enumerate(inputs):
   v=[values[p] if isinstance(p,str) else p for p in args];want=carrier(typ,[mod.oracle(*(q[l] for q in v)) for l in range(n)]);flat=[q for p in names for q in carrier(typ,values[p])];native=[f(*flat) for f in funcs];require(native==want,'stock native versus independent dyadic '+label);trace.update(json.dumps([flat,want]).encode()+b'\n')
   if i<32 or i%67==0:
    vm=[execute_program(checked,e,flat) for e in meta['exports']];require(all(q['status']=='returned' for q in vm) and [q['result'] for q in vm]==want,'stock VM versus independent dyadic');vmcount+=len(vm)
  reports[label]={'scope':typ,'source_sha256':sha(source),'projection':meta,'symbolic_dispatch_proofs':sym,'symbolic_negative_controls':mut,'actual_native_calls':len(inputs)*len(funcs),'actual_logical_rows':len(inputs),'actual_VM_calls':vmcount,'trace_sha256':trace.hexdigest(),'x64_object':{'bytes':len(machine.object_bytes),'sha256':sha(machine.object_bytes)},'x64_shared':{'bytes':so.stat().st_size,'sha256':sha(so.read_bytes())},'a64_object':{'bytes':len(armbytes),'sha256':sha(armbytes),'executed':False},'original_proof':proof};rawfixtures[label]=source.decode('ascii');print(label,len(inputs),len(funcs),len(sym),flush=True)
 base=next(fixtures())[-1]
 mutations={'wrong_profile_dot':base.replace(b'fma.v1',b'fmaXv1'),'CRLF':base.replace(b'\n',b'\r\n'),'non_ascii':base.replace(b'entry',b'entr\xc3\xa9'),'unsupported_op':base.replace(b'fp.fma.rne',b'fp.mul'),'unknown_type':base.replace(b' f32\n',b' f16\n'),'undefined':base.replace(b'fp.fma.rne(v0',b'fp.fma.rne(q0'),'duplicate':base.replace(b'v1:f32',b'v0:f32'),'wrong_arity':base.replace(b'v0,v1,v2',b'v0,v1'),'wrong_result_type':base.replace(b'result:f32',b'result:f64'),'from_bits_wrong_type':base.replace(b'fp.from_bits(a)',b'fp.from_bits(v0)'),'wrong_return':base.replace(b'ret(bits)',b'ret(a)'),'wrong_to_bits':base.replace(b'fp.to_bits(result)',b'fp.to_bits(v0)'),'dead_extra':base.replace(b'  ret(bits)',b'  extra:f32 = fp.const_bits(0x00000000)\n  ret(bits)'),'numeric_decimal':base.replace(b'fp.from_bits(a)',b'fp.const_bits(1.0)'),'short_hex':base.replace(b'fp.from_bits(a)',b'fp.const_bits(0x01)'),'upper_hex':base.replace(b'fp.from_bits(a)',b'fp.const_bits(0x7FC00000)'),'too_many_hex':base.replace(b'fp.from_bits(a)',b'fp.const_bits(0x000000000)'),'extra_line':base+b'\n','oversize':base+b' '*4096}
 for k,v in mutations.items():
  try:parse(v)
  except Refuse as e:negative[k]=str(e)
  else:raise ValueError('profile unexpectedly accepted '+k)
 for typ in ('f32','f64','vec2f32','vec2f64','vec4f32'):
  src=f'hia-asm.v2 hepta.hia.program.v9 fp_probe\nexports(entry)\nfn entry(x:{typ}) -> ({typ}) effects() entry(start)\nblock start(*)\n  ret(x)\nend\n'
  try:assemble_program(src)
  except ValueError as e:require('E_HIA_TYPE' in str(e),'stock type rejection remains');old[typ]=str(e)
  else:raise ValueError('stock typed unexpectedly admitted')
 _require_source_scope();require(not git(core,'status','--short'),'stock source untouched');report={'status':'DETACHED_TYPED_FMA_ACTUAL_PASS','core':CORE,'tree':TREE,'scope':'Bounded ASCII LF explicit bitpattern typed FMA profile, private raw integer Core lowering only; no ordinary typed/ABI admission, installed tool or target authorization, no all-input FP arithmetic proof. Symbolic wrapper evidence assumes exact reviewed kernel semantics; kernel source identities verified. A64 object emit only.','logical_rows':sum(x['actual_logical_rows'] for x in reports.values()),'native_calls':sum(x['actual_native_calls'] for x in reports.values()),'VM_calls':sum(x['actual_VM_calls'] for x in reports.values()),'symbolic_proofs':sum(len(x['symbolic_dispatch_proofs']) for x in reports.values()),'symbolic_mutants':sum(len(x['symbolic_negative_controls']) for x in reports.values()),'negative_controls':negative,'ordinary_type_refusals':old,'reports':reports,'fixtures':rawfixtures};data=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode();require(b'/workspace/' not in data,'private path');(out/'PUBLIC_REPORT.json.gz').write_bytes(gzip.compress(data,mtime=0));print('PASS',report['logical_rows'],report['native_calls'],report['VM_calls'],report['symbolic_proofs'],report['symbolic_mutants'],len(negative),sha(data),flush=True)
if __name__=='__main__':main()
