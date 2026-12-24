"""FP32 integer/Q32 exact HIA source, actual direct FPA proof, Rust/C++ and native VM qualification."""
import argparse,ctypes,gzip,hashlib,json,shutil,struct,subprocess,sys
from pathlib import Path
from raw import CORE,TREE,BASE32,CORE32,BASE64_REF,BASE64,CORE64,MODES,EXPORTS,forward_name,reverse_names,construct,sha,require,git
from numeric import lower,parse,Refuse
from oracle import forward,reverse,forward_rows,reverse_rows,fixtures,typed_cases
from proof import proofs,typed
HERE=Path(__file__).resolve().parent

def pin(b):return {'bytes':len(b),'sha256':sha(b)}
def run(cmd,**kw):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,timeout=90,**kw);require(p.returncode==0,'command failed '+p.stderr.decode(errors='replace')[-1000:]);return p.stdout

def main():
 p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path,required=True);p.add_argument('--base',type=Path,required=True);p.add_argument('--rustc',type=Path,required=True);p.add_argument('--z3-package',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();core=a.hepta.resolve();out=a.output.resolve();base=a.base.read_bytes();require(not out.exists() and not out.is_relative_to(core) and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)),'fresh disk floor');require(git(core,'rev-parse','HEAD').decode().strip()==CORE and git(core,'rev-parse','HEAD^{tree}').decode().strip()==TREE and not git(core,'status','--short'),'exact clean stock');out.mkdir(mode=0o700);sys.path[:0]=[str(core),str(a.z3_package.resolve())]
 import z3 as z
 from hepta.hia_agent_assembly import assemble_program
 from hepta.hia_program_runtime import execute_program
 from hepta.hia_program_native import emit_program_machine,compile_program_machine
 from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
 from tools.check_hia_agent_schema_sources import _require_source_scope
 _require_source_scope();require(z.get_version_string()=='4.15.4','exact solver');raw,checked=construct(core,base);require(raw==(HERE/'binary32_integer_q32.hepta').read_bytes(),'exact raw authored');pr=proofs(z,checked,raw);print('PROOFS',len(pr['conditional_actual_UNSAT']),[(x['name'],x['actual']) for x in pr['direct_all_input_FPA_queries']],len(pr['actual_SAT_mutants']),flush=True)
 def native(program,label):
  im=emit_program_machine(program);obj=out/(label+'.o');so=out/(label+'.so');log=[];r=compile_program_machine(im,program=program,output=obj,kind='object',linker='/missing/no-linker',command_log=log,timeout_seconds=20);require(not log and obj.read_bytes()==im.object_bytes and r['claims']['direct_machine_code'] and not r['claims']['assembler_used'],'actual stock direct object');compile_program_machine(im,program=program,output=so,kind='shared',linker='ld',command_log=[],timeout_seconds=20);arm=emit_program_aarch64_direct(program);require(arm.object_bytes[:4]==b'\x7fELF' and int.from_bytes(arm.object_bytes[18:20],'little')==183,'actual A64 object');return ctypes.CDLL(str(so)),{'x64_object':pin(im.object_bytes),'x64_shared':pin(so.read_bytes()),'a64_object':{**pin(arm.object_bytes),'executed':False}}
 dll,raw_artifacts=native(checked,'raw');f={};raw_reports={};ins=[];outs=[]
 for e in EXPORTS:
  fn=getattr(dll,e);fn.argtypes=[ctypes.c_uint64];fn.restype=ctypes.c_uint32 if e.endswith('_status') else ctypes.c_uint64;f[e]=fn
 for kind,rows,names in [('forward',forward_rows(),[forward_name(m) for m in MODES]),('reverse',reverse_rows(),[e for m in MODES for e in reverse_names(m)])]:
  trace=hashlib.sha256();vm=0
  for i,x in enumerate(rows):
   want=[forward(m,x) for m in MODES] if kind=='forward' else [v for m in MODES for v in reverse(m,x)];arg=x if kind=='forward' else x|0xfedc123400000000;actual=[f[k](arg) for k in names];require(actual==want,'actual raw FP32 integer/Q32 status value');trace.update(struct.pack('<'+str(1+len(want))+'Q',x,*want));ins.append(struct.pack('<2Q',int(kind=='reverse'),x));outs.append(struct.pack('<'+str(len(want))+'Q',*want))
   if i<24 or i%709==0:
    for k,v in zip(names,want):
     r=execute_program(checked,k,[arg]);require(r['status']=='returned' and r['result']==v,'actual raw bridge VM');vm+=1
  raw_reports[kind]={'rows':len(rows),'actual_native_calls':len(rows)*len(names),'actual_VM_calls':vm,'trace_sha256':trace.hexdigest()};print(kind,len(rows),len(rows)*len(names),vm,flush=True)
 rust=out/'ref_rust';cpp=out/'ref_cpp';run([a.rustc.resolve(),'--edition=2024','-C','opt-level=2',HERE/'reference.rs','-o',rust]);run(['g++','-std=c++20','-O2','-fno-fast-math','-ffp-contract=off',HERE/'reference.cpp','-o',cpp]);inp=b''.join(ins);want=b''.join(outs);require(run([rust],input=inp)==run([cpp],input=inp)==want,'real Rust/C++ FP32 RNE/status exact integer oracle');reports={}
 for label,source in fixtures():
  ast,g,program,meta=lower(core,source,base);sym=typed(z,program,ast);dll,art=native(program,label);funcs=[]
  for i,e in enumerate(meta['exports']):
   fn=getattr(dll,e);fn.argtypes=[ctypes.c_uint64 if ast['forward'] else ctypes.c_uint32];fn.restype=ctypes.c_uint32 if ast['forward'] or i==0 else ctypes.c_uint64;funcs.append(fn)
  rows=list(typed_cases(label));trace=hashlib.sha256();vm=0
  for i,(flat,v) in enumerate(rows):
   require([fn(*flat) for fn in funcs]==v,'actual detached integer bridge x64');trace.update(json.dumps([flat,v]).encode()+b'\n')
   if i<16 or i%67==0:
    rr=[execute_program(program,e,flat) for e in meta['exports']];require(all(x['status']=='returned' for x in rr) and [x['result'] for x in rr]==v,'actual detached VM bridge');vm+=len(funcs)
  reports[label]={'source':source.decode(),'projection':meta,'all_input_wrapper_proofs':sym,'actual_logical_rows':len(rows),'actual_native_calls':len(rows)*len(funcs),'actual_VM_calls':vm,'trace_sha256':trace.hexdigest(),**art};print(label,len(rows),len(funcs),vm,flush=True)
 src=next(fixtures())[1];bad={'wrong_profile':src.replace(b'.v1',b'Xv1'),'wrong_direction':src.replace(b'u64_to_f32',b'f32_to_u64'),'wrong_carrier':src.replace(b'u64bits',b'i64bits',1),'wrong_op':src.replace(b'fp.from_integer.rne',b'fp.from_q32.rne'),'wrong_round':src.replace(b'.rne',b'.rtz'),'wrong_type':src.replace(b'x:u64',b'x:i64'),'wrong_operand':src.replace(b'from_integer.rne(x)',b'from_integer.rne(a)'),'wrong_return':src.replace(b'ret(r)',b'ret(a)'),'CRLF':src.replace(b'\n',b'\r\n'),'extra':src+b'\n'};rev=next(s for l,s in fixtures() if l=='f32_to_i64_q32');bad['status_dropped']=rev.replace(b'iq32_status',b'iq32');bad['wrong_status_carrier']=rev.replace(b'i64q32bits_status_value',b'u64q32bits_status_value');neg={};stock={}
 for k,v in bad.items():
  try:parse(v)
  except Refuse as e:neg[k]=str(e)
  else:raise ValueError('unexpected detached acceptance '+k)
 for typ in ('f32','f64','vec2f32','vec2f64','vec4f32'):
  src=f'hia-asm.v2 hepta.hia.program.v9 fp_probe\nexports(entry)\nfn entry(x:{typ}) -> ({typ}) effects() entry(start)\nblock start(*)\n  ret(x)\nend\n'
  try:assemble_program(src)
  except ValueError as e:require('E_HIA_TYPE' in str(e),'unchanged ordinary type refusal');stock[typ]=str(e)
  else:raise ValueError('ordinary type accepted')
 _require_source_scope();require(not git(core,'status','--short'),'stock source unchanged');report={'status':'PURE_FP32_INTEGER_Q32_STATUS_VALUE_ACTUAL_PASS','core':CORE,'tree':TREE,'prior_fp32_source':BASE32,'prior_fp32_core':CORE32,'prior_fp64_commit':BASE64_REF,'prior_fp64_source':BASE64,'prior_fp64_core':CORE64,'raw_source':pin(raw),'raw_core':pin(checked.canonical_bytes),'proofs':pr,'raw_reports':raw_reports,'raw_artifacts':raw_artifacts,'reference_input':pin(inp),'actual_Rust_CXX_and_exact_integer_output':pin(want),'Rust':pin(rust.read_bytes()),'CXX':pin(cpp.read_bytes()),'typed_logical_rows':sum(r['actual_logical_rows'] for r in reports.values()),'typed_native_calls':sum(r['actual_native_calls'] for r in reports.values()),'typed_VM_calls':sum(r['actual_VM_calls'] for r in reports.values()),'typed_all_input_proofs':sum(len(r['all_input_wrapper_proofs']) for r in reports.values()),'negative_controls':neg,'ordinary_type_refusals':stock,'reports':reports};data=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode();require(b'/workspace/' not in data,'private paths');(out/'PUBLIC_REPORT.json.gz').write_bytes(gzip.compress(data,mtime=0));print('PASS',sum(r['actual_native_calls'] for r in raw_reports.values()),report['typed_logical_rows'],report['typed_native_calls'],report['typed_VM_calls'],report['typed_all_input_proofs'],len(neg),sha(data),flush=True)
if __name__=='__main__':main()
