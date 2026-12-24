"""Actual exact width-cast source, direct FPA proof and independent hardware/dyadic differential."""
import argparse,ctypes,gzip,hashlib,json,shutil,struct,subprocess,sys
from pathlib import Path
from raw import CORE,TREE,PRIOR,BASE_SHA,BASE_CORE,construct,sha,require,EXPORTS
from numeric import TYPES,lower,parse,Refuse
from oracle import cast,corpus,fixtures,typed_cases
from proof import proofs,typed
HERE=Path(__file__).resolve().parent

def pin(b):return {'bytes':len(b),'sha256':sha(b)}
def git(r,*a):return subprocess.check_output(['git','-C',str(r),*a])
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
 _require_source_scope();require(z.get_version_string()=='4.15.4','exact solver');raw,checked=construct(base);require(raw==(HERE/'numeric_width_conversion.hepta').read_bytes(),'exact authored source');pr=proofs(z,checked,raw);print('PROOFS',pr['direct'],len(pr['additional_proofs']),len(pr['mutants']),flush=True)
 def native(program,label):
  im=emit_program_machine(program);obj=out/(label+'.o');so=out/(label+'.so');log=[];r=compile_program_machine(im,program=program,output=obj,kind='object',linker='/missing/no-linker',command_log=log,timeout_seconds=20);require(not log and obj.read_bytes()==im.object_bytes and r['claims']['direct_machine_code'] and not r['claims']['assembler_used'],'direct object');compile_program_machine(im,program=program,output=so,kind='shared',linker='ld',command_log=[],timeout_seconds=20);arm=emit_program_aarch64_direct(program);require(arm.object_bytes[:4]==b'\x7fELF' and int.from_bytes(arm.object_bytes[18:20],'little')==183,'actual A64 object');return ctypes.CDLL(str(so)),{'x64_object':pin(im.object_bytes),'x64_shared':pin(so.read_bytes()),'a64_object':{**pin(arm.object_bytes),'executed':False}}
 dll,raw_artifacts=native(checked,'raw');f={};inputs=[];outputs=[];raw_reports={}
 for e in EXPORTS:
  fn=getattr(dll,e);fn.argtypes=[ctypes.c_uint64]*(2 if e=='binary64_pair_narrow_bits' else 1);fn.restype=ctypes.c_uint64;f[e]=fn
 for w in (32,64):
  vals=corpus(w);n=len(vals);tr=hashlib.sha256();vm=0;ng=3 if w==32 else 2
  for i,x in enumerate(vals):
   y=vals[(i*17+73)%n];want=cast(w,x);other=cast(w,y);inputs.append(struct.pack('<2Q',w,x));outputs.append(struct.pack('<Q',want))
   if w==32:
    args=[[x|0xfedc123400000000],[x|(y<<32)],[x|(y<<32)]];expected=[want,want,other];names=EXPORTS[:1]+EXPORTS[2:4]
   else:args=[[x],[x,y]];expected=[want,want|(other<<32)];names=(EXPORTS[1],EXPORTS[4])
   actual=[f[k](*v) for k,v in zip(names,args)];require(actual==expected,'actual raw width conversion');tr.update(struct.pack('<'+str(1+len(expected))+'Q',x,*expected))
   if i<24 or i%709==0:
    for k,v,want0 in zip(names,args,expected):
     r=execute_program(checked,k,v);require(r['status']=='returned' and r['result']==want0,'actual raw width VM');vm+=1
  raw_reports[str(w)]={'rows':n,'native_calls':n*ng,'VM_calls':vm,'trace_sha256':tr.hexdigest()};print('RAW',w,n,n*ng,vm,flush=True)
 rust=out/'ref_rust';cpp=out/'ref_cpp';run([a.rustc.resolve(),'--edition=2024','-C','opt-level=2',HERE/'reference.rs','-o',rust]);run(['g++','-std=c++20','-O2','-fno-fast-math','-ffp-contract=off',HERE/'reference.cpp','-o',cpp]);inp=b''.join(inputs);want=b''.join(outputs);require(run([rust],input=inp)==run([cpp],input=inp)==want,'direct Rust/C++ width casts and independent dyadic reference');reports={}
 for label,src in fixtures():
  ast,g,program,meta=lower(src,base);sym=typed(z,program,ast);dll,art=native(program,label);funcs=[];ct=ctypes.c_uint32 if label=='f32_to_f64' else ctypes.c_uint64;rt=ctypes.c_uint32 if label=='f64_to_f32' else ctypes.c_uint64
  for e in meta['exports']:
   fn=getattr(dll,e);fn.argtypes=[ct]*ast['words'];fn.restype=rt;funcs.append(fn)
  tr=hashlib.sha256();vm=0;rows=list(typed_cases(label))
  for i,(flat,v) in enumerate(rows):
   require([fn(*flat) for fn in funcs]==v,'actual typed width native');tr.update(json.dumps([flat,v]).encode()+b'\n')
   if i<16 or i%67==0:
    rr=[execute_program(program,e,flat) for e in meta['exports']];require(all(x['status']=='returned' for x in rr) and [x['result'] for x in rr]==v,'actual typed width VM');vm+=len(funcs)
  reports[label]={'source':src.decode(),'projection':meta,'all_input_wrapper_proofs':sym,'actual_logical_rows':len(rows),'actual_native_calls':len(rows)*len(funcs),'actual_VM_calls':vm,'trace_sha256':tr.hexdigest(),**art};print(label,len(rows),len(funcs),vm,flush=True)
 src=next(fixtures())[1];bad={'wrong_profile':src.replace(b'.v1',b'Xv1'),'wrong_direction':src.replace(b'f32_to_f64',b'f64_to_f32'),'wrong_carrier':src.replace(b'bits32',b'bits64',1),'wrong_op':src.replace(b'widen.exact',b'narrow.rne'),'wrong_mode':src.replace(b'widen.exact',b'widen.rne'),'wrong_source_type':src.replace(b'x:f32',b'x:f64'),'wrong_target_type':src.replace(b'y:f64',b'y:f32'),'wrong_operand':src.replace(b'widen.exact(x)',b'widen.exact(a)'),'wrong_return':src.replace(b'ret(r)',b'ret(a)'),'CRLF':src.replace(b'\n',b'\r\n'),'extra':src+b'\n'};neg={};stock={}
 for k,v in bad.items():
  try:parse(v)
  except Refuse as e:neg[k]=str(e)
  else:raise ValueError('detached accepted '+k)
 for typ in ('f32','f64','vec2f32','vec2f64','vec4f32'):
  src=f'hia-asm.v2 hepta.hia.program.v9 fp_probe\nexports(entry)\nfn entry(x:{typ}) -> ({typ}) effects() entry(start)\nblock start(*)\n  ret(x)\nend\n'
  try:assemble_program(src)
  except ValueError as e:require('E_HIA_TYPE' in str(e),'old stock type refusal');stock[typ]=str(e)
  else:raise ValueError('ordinary type admitted')
 _require_source_scope();require(not git(core,'status','--short'),'stock unchanged');report={'status':'EXACT_BINARY32_BINARY64_WIDTH_CAST_ACTUAL_PASS','core':CORE,'tree':TREE,'base_commit':PRIOR,'base_source':BASE_SHA,'base_core':BASE_CORE,'raw_source':pin(raw),'raw_core':pin(checked.canonical_bytes),'all_input_source_proofs':pr,'raw_reports':raw_reports,'raw_artifacts':raw_artifacts,'actual_reference_input':pin(inp),'actual_Rust_CXX_and_exact_oracle_output':pin(want),'reference_Rust':pin(rust.read_bytes()),'reference_CXX':pin(cpp.read_bytes()),'typed_logical_rows':sum(r['actual_logical_rows'] for r in reports.values()),'typed_native_calls':sum(r['actual_native_calls'] for r in reports.values()),'typed_VM_calls':sum(r['actual_VM_calls'] for r in reports.values()),'typed_proofs':sum(len(r['all_input_wrapper_proofs']) for r in reports.values()),'negative_controls':neg,'ordinary_type_refusals':stock,'reports':reports};data=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode();require(b'/workspace/' not in data,'private paths');(out/'PUBLIC_REPORT.json.gz').write_bytes(gzip.compress(data,mtime=0));print('PASS',sum(r['native_calls'] for r in raw_reports.values()),report['typed_logical_rows'],report['typed_native_calls'],report['typed_VM_calls'],report['typed_proofs'],len(neg),sha(data),flush=True)
if __name__=='__main__':main()
