"""Exact pinned module composition, independent mixed-SSA rational and symbolic/native qualification."""
import argparse,ctypes,gzip,hashlib,json,shutil,subprocess,sys
from pathlib import Path
from unified import CORE,TREE,PINS,INPUT,parse,lower,load_modules,Refuse,req,sha
from semantic import fixtures,source,cases
from proof import prove
HERE=Path(__file__).resolve().parent

def pin(b):return {'bytes':len(b),'sha256':sha(b)}
def git(r,*a):return subprocess.check_output(['git','-C',str(r),*a])
def module_paths(a):
 req(bool(a.kernel_map)!=bool(a.kernel_root),'exact one kernel source binding')
 return {k:Path(v).resolve() for k,v in json.loads(a.kernel_map.read_bytes()).items()} if a.kernel_map else {k:a.kernel_root.resolve()/v[1] for k,v in PINS.items()}

def main():
 p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path,required=True);p.add_argument('--kernel-map',type=Path);p.add_argument('--kernel-root',type=Path);p.add_argument('--z3-package',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();core=a.hepta.resolve();out=a.output.resolve();req(not out.exists() and not out.is_relative_to(core) and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)),'fresh disk floor');req(git(core,'rev-parse','HEAD').decode().strip()==CORE and git(core,'rev-parse','HEAD^{tree}').decode().strip()==TREE and not git(core,'status','--short'),'exact stock source');out.mkdir(mode=0o700);sys.path[:0]=[str(core),str(a.z3_package.resolve())]
 import z3 as z
 from hepta.hia_agent_assembly import assemble_program
 from hepta.hia_program_runtime import execute_program
 from hepta.hia_program_native import emit_program_machine,compile_program_machine
 from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
 from tools.check_hia_agent_schema_sources import _require_source_scope
 _require_source_scope();req(z.get_version_string()=='4.15.4','exact solver');mods=load_modules(module_paths(a));reports={};witnesses=[];coverage=set();functions=set()
 for d in fixtures():
  label=d['label'];src=source(d);ast,g,checked,meta=lower(src,mods);q,mut=prove(z,d,checked,label.endswith('_full_arithmetic'));coverage.update(tuple(x) for x in meta['selected_roots']);functions.update((x['module'],x['original_function']) for x in meta['selected_kernels']);req(all(0<=x['typed_span'][0]<x['typed_span'][1]<len(src) and (x['generated_line'] is None or 1<=x['generated_line']<=len(g.splitlines())) for x in meta['source_map']),'exact byte source map');im=emit_program_machine(checked);obj=out/(label+'.o');so=out/(label+'.so');log=[];r=compile_program_machine(im,program=checked,output=obj,kind='object',linker='/missing/no-linker',command_log=log,timeout_seconds=20);req(not log and obj.read_bytes()==im.object_bytes and r['claims']['direct_machine_code'] and not r['claims']['assembler_used'],'stock direct object');compile_program_machine(im,program=checked,output=so,kind='shared',linker='ld',command_log=[],timeout_seconds=20);arm=emit_program_aarch64_direct(checked);req(arm.object_bytes[:4]==b'\x7fELF' and int.from_bytes(arm.object_bytes[18:20],'little')==183,'stock A64 object');dll=ctypes.CDLL(str(so));fns=[];argtypes=[ctypes.c_uint32 if t=='bits32' else ctypes.c_uint64 for _,t in d['params'] for _ in range(INPUT[t])]
  for e in meta['exports']:
   f=getattr(dll,e);f.argtypes=argtypes;f.restype=ctypes.c_uint64;fns.append(f)
  trace=hashlib.sha256();vm=0;rows=list(cases(d))
  for i,(flat,v) in enumerate(rows):
   got=[f(*flat) for f in fns];req(got==v,'mixed actual native reference '+label+' row '+str(i)+' '+str(flat)+' got '+str(got)+' expected '+str(v));trace.update(json.dumps([flat,v]).encode()+b'\n')
   if i<6 or i%67==0:
    rr=[execute_program(checked,e,flat) for e in meta['exports']];req(all(x['status']=='returned' for x in rr) and [x['result'] for x in rr]==v,'mixed actual VM oracle '+label);vm+=len(fns)
   if label.endswith('_fma_vs_explicit_separate') and got[0]!=got[1] and len(witnesses)<16:witnesses.append({'fixture':label,'actual_arguments':flat,'actual_separate':got[0],'actual_fused':got[1]})
  reports[label]={'source':src.decode(),'projection':meta,'conditional_refinement_UNSAT':q,'SAT_routing_mutants':mut,'actual_logical_rows':len(rows),'actual_native_calls':len(rows)*len(fns),'actual_VM_calls':vm,'trace_sha256':trace.hexdigest(),'x64_object':pin(im.object_bytes),'x64_shared':pin(so.read_bytes()),'a64_object':{**pin(arm.object_bytes),'executed':False}};print(label,len(rows),len(fns),meta['selected_prior_function_count'],flush=True)
 req({r['fixture'] for r in witnesses}=={'f32_fma_vs_explicit_separate','f64_fma_vs_explicit_separate'},'actual contraction negative witness both widths');neg={};stock={};sample=source(next(fixtures()));bad={'wrong_version':sample.replace(b'.v1',b'Xv1'),'implicit_fusion':sample.replace(b'fp.mul.rne',b'fp.madd.rne'),'wrong_rounding':sample.replace(b'.rne',b'.rtz',1),'wrong_width':sample.replace(b'x:f32',b'x:f64'),'undefined_value':sample.replace(b'fp.mul.rne(x,y)',b'fp.mul.rne(x,other)'),'duplicate_SSA':sample.replace(b'p:f32',b'x:f32',1),'raw_bits_as_typed':sample.replace(b'fp.mul.rne(x,y)',b'fp.mul.rne(a,y)'),'wrong_comparison_result':sample.replace(b'cmp:bool',b'cmp:f32'),'wrong_return_type':sample.replace(b'-> (bits32,bool)',b'-> (bits64,bool)'),'FP_flags':sample.replace(b'fp.add.rne',b'fp.add.rne.flags'),'CRLF':sample.replace(b'\n',b'\r\n'),'nonascii':sample.replace(b'entry',b'entr\xc3\xa9'),'unused_value':sample.replace(b'  ret(bits,cmp)',b'  unused:f32 = fp.const_bits(0x00000000)\n  ret(bits,cmp)'),'too_many_parameter_words':sample.replace(b'a:bits32,b:bits32,c:bits32',b'a:bits2x64,b:bits2x64,c:bits2x64,d:bits32'),'too_many_output_words':sample.replace(b'-> (bits32,bool)',b'-> (bits2x64,bool)')}
 st=source(next(d for d in fixtures() if d['label']=='scalar_status_chain'));bad['dropped_reverse_status']=st.replace(b'-> (bits32,status)',b'-> (bits32)').replace(b'  code:status = int.status(st)\n',b'').replace(b'ret(bits,code)',b'ret(bits)');bad['status_value_implicitly_coerced']=st.replace(b'int.value_or_zero_bits(st)',b'int.to_bits(st)');bad['wrong_integer_mode']=st.replace(b'fp.from_integer.rne(i)',b'fp.from_q32.rne(i)');w=source(next(d for d in fixtures() if d['label']=='scalar_mixed_width'));bad['wrong_width_direction']=w.replace(b'fp.widen.exact(x)',b'fp.narrow.rne(x)');bad['wrong_bit_literal']=w.replace(b'0x3ff0000000000000',b'0x3ff00000')
 for k,v in bad.items():
  try:parse(v)
  except Refuse as e:neg[k]=str(e)
  else:raise ValueError('unexpected unified acceptance '+k)
 for typ in ('f32','f64','vec2f32','vec2f64','vec4f32'):
  s=f'hia-asm.v2 hepta.hia.program.v9 fp_probe\nexports(entry)\nfn entry(x:{typ}) -> ({typ}) effects() entry(start)\nblock start(*)\n  ret(x)\nend\n'
  try:assemble_program(s)
  except ValueError as e:req('E_HIA_TYPE' in str(e),'stock type refusal');stock[typ]=str(e)
  else:raise ValueError('stock accepted typed FP')
 _require_source_scope();req(not git(core,'status','--short'),'stock untouched');report={'status':'DETACHED_UNIFIED_NUMERIC_ACTUAL_PASS','core':CORE,'tree':TREE,'kernel_pins':{k:{'commit':v['commit'],'path':v['path'],'source':v['source'],'core':v['core'],'original_function_count':len(v['functions'])} for k,v in mods.items()},'selected_root_inventory':sorted(coverage),'selected_unique_prior_functions':sorted(functions),'logical_rows':sum(r['actual_logical_rows'] for r in reports.values()),'native_calls':sum(r['actual_native_calls'] for r in reports.values()),'VM_calls':sum(r['actual_VM_calls'] for r in reports.values()),'conditional_refinements':sum(len(r['conditional_refinement_UNSAT']) for r in reports.values()),'routing_mutants':sum(len(r['SAT_routing_mutants']) for r in reports.values()),'noncontraction_witnesses':witnesses,'negative_controls':neg,'ordinary_type_refusals':stock,'reports':reports};raw=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode();req(b'/workspace/' not in raw,'private paths');(out/'PUBLIC_REPORT.json.gz').write_bytes(gzip.compress(raw,mtime=0));print('PASS',len(reports),report['logical_rows'],report['native_calls'],report['VM_calls'],report['conditional_refinements'],report['routing_mutants'],len(neg),len(coverage),len(functions),sha(raw),flush=True)
if __name__=='__main__':main()
