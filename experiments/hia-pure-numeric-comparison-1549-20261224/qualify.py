"""Actual exact comparison source, all-input proofs, stock native/VM and independent reference."""
import argparse,ctypes,gzip,hashlib,json,shutil,struct,subprocess,sys
from pathlib import Path
from raw import CORE,TREE,PRED,TYPES,generate,sha,require,names
from numeric import lower,parse,Refuse
from oracle import pairs,ordered,total,fixtures,typed_cases
from proof import raw_proofs,typed_proof
HERE=Path(__file__).resolve().parent
OLD='f360e0af6f72db4007d5095898eba1e1a0fc2f6e';OLD_PATH='experiments/hia-binary64-class-order-1549-20261224/binary64_class_order.hepta';OLD_SHA='b908e7e3755864d899e1163dda53806c5147ff248d4033e485f620b108e4e433'
def pin(b):return {'bytes':len(b),'sha256':sha(b)}
def git(r,*a):return subprocess.check_output(['git','-C',str(r),*a])
def run(cmd,**kw):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,timeout=60,**kw);require(p.returncode==0,'command failed '+p.stderr.decode(errors='replace')[-1000:]);return p.stdout

def main():
 p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path,required=True);p.add_argument('--rustc',type=Path,required=True);p.add_argument('--z3-package',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();core=a.hepta.resolve();out=a.output.resolve();require(not out.exists() and not out.is_relative_to(core) and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)),'fresh disk floor');require(git(core,'rev-parse','HEAD').decode().strip()==CORE and git(core,'rev-parse','HEAD^{tree}').decode().strip()==TREE and not git(core,'status','--short'),'exact clean stock');out.mkdir(mode=0o700);sys.path[:0]=[str(core),str(a.z3_package.resolve())]
 import z3 as z
 from hepta.hia_agent_assembly import assemble_program
 from hepta.hia_program_runtime import execute_program
 from hepta.hia_program_native import emit_program_machine,compile_program_machine
 from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
 from tools.check_hia_agent_schema_sources import _require_source_scope
 _require_source_scope();require(z.get_version_string()=='4.15.4','exact solver');raw=generate();require(raw==(HERE/'binary_numeric_compare.hepta').read_bytes(),'deterministic authored raw source');checked=assemble_program(raw);old=git(core,'show',OLD+':'+OLD_PATH);require(sha(old)==OLD_SHA,'exact prior FP64 partial order');oldprogram=assemble_program(old);proof,mutants=raw_proofs(z,checked,raw,oldprogram);print('PROOFS',len(proof),len(mutants),flush=True)
 def native(program,label):
  im=emit_program_machine(program);obj=out/(label+'.o');so=out/(label+'.so');log=[];r=compile_program_machine(im,program=program,output=obj,kind='object',linker='/missing/no-linker',command_log=log,timeout_seconds=20);require(not log and obj.read_bytes()==im.object_bytes and r['claims']['direct_machine_code'] and not r['claims']['assembler_used'],'direct native object');compile_program_machine(im,program=program,output=so,kind='shared',linker='ld',command_log=[],timeout_seconds=20);arm=emit_program_aarch64_direct(program);require(arm.object_bytes[:4]==b'\x7fELF' and int.from_bytes(arm.object_bytes[18:20],'little')==183,'actual A64 object');return ctypes.CDLL(str(so)),{'x64_object':pin(im.object_bytes),'x64_shared':pin(so.read_bytes()),'a64_object':{**pin(arm.object_bytes),'executed':False}}
 dll,raw_artifacts=native(checked,'raw');data=[];wantdata=[];raw_reports={};all_rows={32:pairs(32),64:pairs(64)}
 for w,rows in all_rows.items():
  funcs={};nn=names(w);n=len(rows)
  for i,k in enumerate(nn):
   f=getattr(dll,k);f.argtypes=[ctypes.c_uint64]*(4 if w==64 and i>=2 else 2);f.restype=ctypes.c_uint64;funcs[k]=f
  trace=hashlib.sha256();vm=0
  for i,(x,y) in enumerate(rows):
   xx,yy=rows[(i*17+73)%n];v=ordered(w,x,y);t=total(w,x,y);vh=ordered(w,xx,yy);th=total(w,xx,yy);pair=[x|(xx<<32),y|(yy<<32)] if w==32 else [x,xx,y,yy];scalar=[x|0xa124f78600000000,y|0xfedb135700000000] if w==32 else [x,y];expected=[v,t,v|(vh<<8),t|(th<<2)]
   got=[funcs[nn[0]](*scalar),funcs[nn[1]](*scalar),funcs[nn[2]](*pair),funcs[nn[3]](*pair)];require(got==expected,'actual raw compare result');trace.update(struct.pack('<6Q',x,y,*expected));data.append(struct.pack('<3Q',w,x,y));wantdata.append(struct.pack('<2Q',v,t))
   if i<24 or i%997==0:
    for j,k in enumerate(nn):
     r=execute_program(checked,k,scalar if j<2 else pair);require(r['status']=='returned' and r['result']==expected[j],'actual comparison VM');vm+=1
  raw_reports[str(w)]={'rows':n,'actual_native_calls':n*4,'actual_VM_calls':vm,'trace_sha256':trace.hexdigest()};print('RAW',w,n,n*4,vm,flush=True)
 rust=out/'reference';run([a.rustc.resolve(),'--edition=2024','-C','opt-level=2',HERE/'reference.rs','-o',rust]);inp=b''.join(data);want=b''.join(wantdata);require(run([rust],input=inp)==want,'actual Rust ordered predicates and total_cmp reference matches independent integer oracle');reports={}
 for label,typ,op,src in fixtures():
  ast,g,program,meta=lower(src);proof_t=typed_proof(z,program,ast);dll,art=native(program,label);f=dll.typed_entry0;ct=ctypes.c_uint32 if typ=='f32' else ctypes.c_uint64;f.argtypes=[ct]*(4 if typ=='vec2f64' else 2);f.restype=ctypes.c_uint64;trace=hashlib.sha256();vm=0;rows=list(typed_cases(typ,op))
  for i,(flat,v) in enumerate(rows):
   require(f(*flat)==v,'actual detached compare x64');trace.update(json.dumps([flat,[v]]).encode()+b'\n')
   if i<12 or i%67==0:
    r=execute_program(program,'typed_entry0',flat);require(r['status']=='returned' and r['result']==v,'actual detached compare VM');vm+=1
  reports[label]={'source':src.decode(),'projection':meta,'actual_all_input_proof':proof_t,'actual_logical_rows':len(rows),'actual_native_calls':len(rows),'actual_VM_calls':vm,'trace_sha256':trace.hexdigest(),**art};print(label,len(rows),vm,flush=True)
 s=next(fixtures())[-1];negative={'wrong_profile':s.replace(b'.v1',b'Xv1'),'wrong_type':s.replace(b' f32\n',b' f16\n'),'wrong_carrier':s.replace(b'bits32',b'bits64',1),'wrong_return_kind':s.replace(b' -> bool',b' -> order'),'unknown_predicate':s.replace(b'fp.eq',b'fp.ne'),'unordered_wrong_kind':s.replace(b'fp.eq',b'fp.raw_total_cmp'),'wrong_operands':s.replace(b'(y,x)',b'(y,y)'),'wrong_conversion':s.replace(b'fp.from_bits(a)',b'fp.from_bits(x)'),'omit_alias':s.replace(b'  y:f32 = fp.from_bits(b)\n',b''),'ordinary_fma_not_admitted':s.replace(b'fp.eq',b'fp.fma.rne'),'wrong_return':s.replace(b'ret(r)',b'ret(a)'),'CRLF':s.replace(b'\n',b'\r\n'),'oversize':s+b' '*1024};neg={};stock={}
 for k,v in negative.items():
  try:parse(v)
  except Refuse as e:neg[k]=str(e)
  else:raise ValueError('detached accepted '+k)
 for typ in ('f32','f64','vec2f32','vec2f64','vec4f32'):
  s=f'hia-asm.v2 hepta.hia.program.v9 fp_probe\nexports(entry)\nfn entry(x:{typ}) -> ({typ}) effects() entry(start)\nblock start(*)\n  ret(x)\nend\n'
  try:assemble_program(s)
  except ValueError as e:require('E_HIA_TYPE' in str(e),'ordinary refusal');stock[typ]=str(e)
  else:raise ValueError('ordinary type accepted')
 _require_source_scope();require(not git(core,'status','--short'),'stock source untouched');report={'status':'PURE_FP32_FP64_ORDERED_AND_RAW_TOTAL_COMPARE_ACTUAL_PASS','core':CORE,'tree':TREE,'raw_source':pin(raw),'raw_core':pin(checked.canonical_bytes),'exact_prior_FP64_partial_order':{'commit':OLD,'source':pin(old),'core':pin(oldprogram.canonical_bytes)},'raw_all_input_proofs':proof,'raw_symbolic_mutants':mutants,'raw_reports':raw_reports,'raw_artifacts':raw_artifacts,'actual_Rust_reference':pin(rust.read_bytes()),'actual_Rust_input':pin(inp),'actual_Rust_and_exact_integer_output':pin(want),'typed_logical_rows':sum(r['actual_logical_rows'] for r in reports.values()),'typed_VM_calls':sum(r['actual_VM_calls'] for r in reports.values()),'typed_all_input_proofs':len(reports),'negative_controls':neg,'ordinary_type_refusals':stock,'reports':reports};raw=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode();require(b'/workspace/' not in raw,'private paths');(out/'PUBLIC_REPORT.json.gz').write_bytes(gzip.compress(raw,mtime=0));print('PASS',sum(r['actual_native_calls'] for r in raw_reports.values()),report['typed_logical_rows'],report['typed_VM_calls'],len(proof),len(reports),len(neg),sha(raw),flush=True)
if __name__=='__main__':main()
