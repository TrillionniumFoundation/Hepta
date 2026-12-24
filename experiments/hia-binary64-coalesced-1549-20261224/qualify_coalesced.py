#!/usr/bin/env python3
"""Exact prior source and native rows replay, new mixed arithmetic VM/native oracle and paired real x64 benchmark."""
import argparse,collections,gzip,hashlib,importlib.util,json,math,platform,random,re,shutil,statistics,struct,subprocess,sys,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from generate_module import CORE,PINS,EXPORTS,generate,original,git,pin,require
import elf_binding as eb
eb.EXPORTS=EXPORTS
TREE='7525e5bbc2edd81efe5c127950244954aa06df04'
S=1<<63;F=(1<<52)-1;INF=0x7ff<<52;NAN=INF|(1<<51)
def wire(v):return (json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def read_module(root,key,out):
 path=out/(key+'_prior.py');raw=original(root,key,4);path.write_bytes(raw)
 spec=importlib.util.spec_from_file_location('prior_'+key,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m,pin(raw)
def run(cmd,timeout=60):
 p=subprocess.run([str(v) for v in cmd],capture_output=True,timeout=timeout);require(p.returncode==0,'actual command failed '+p.stderr.decode(errors='replace')[-600:]);return p.stdout,p.stderr
def make_inputs():
 rng=random.Random(59243)
 # Exact ordinary finite mixed arithmetic and wide signed/raw corner workloads.
 edges=[0,1,2,3,F,1<<52,(1<<52)+1,0x3fe0000000000000,0x3ff0000000000000,0x3ff0000000000001,0x3ff8000000000000,0x4000000000000000,INF-1,INF,INF+1,NAN]
 edge=[v|s for s in (0,S) for v in edges]
 boundary=[(a,b,c) for a in edge for b in edge for c in edge]
 broad=[(rng.getrandbits(64),rng.getrandbits(64),rng.getrandbits(64)) for _ in range(32768)]
 exponent=[]
 for e in range(2047):
  a=e<<52|rng.getrandbits(52);b=(2046-e)<<52|rng.getrandbits(52);c=0x3ff0000000000000|rng.getrandbits(52)
  exponent.extend([(a,b,c),(a|S,b,c|S),(a,b|S,c)])
 normal=[tuple((rng.randrange(1021,1026)<<52)|rng.getrandbits(52) for _ in range(3)) for _ in range(8192)]
 wide=[]
 for i in range(8192):
  def v():
   k=rng.randrange(12)
   if k==0:return rng.choice(edge)
   if k==1:return rng.getrandbits(52)|(rng.randrange(2)<<63)
   return rng.getrandbits(64)
  wide.append((v(),v(),v()))
 return [('signed_boundary_cartesian',boundary),('raw_random',broad),('all_exponent_complement_strata',exponent)],normal,wide
def main():
 p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path,required=True);p.add_argument('--rustc',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 core=a.hepta.resolve(strict=True);rust=a.rustc.resolve(strict=True);out=a.output.absolute()
 require(out.parent.resolve(strict=True)==out.parent and not out.exists() and not out.is_relative_to(core),'fresh external output required');require(shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)),'disk floor3.5GiB');require(platform.system()=='Linux' and platform.machine() in ('x86_64','amd64'),'actual x64 host required')
 require(git(core,'rev-parse','HEAD').decode().strip()==CORE and git(core,'rev-parse','HEAD^{tree}').decode().strip()==TREE and not git(core,'status','--short'),'exact clean stock source')
 sys.path.insert(0,str(core));from hepta.hia_agent_assembly import assemble_program
 from hepta.hia_program_runtime import execute_program
 from hepta.hia_program_native import emit_program_machine,compile_program_machine
 from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
 from tools.check_hia_agent_schema_sources import _require_source_scope
 _require_source_scope();src,inv=generate(core);require(src==(HERE/'binary64_coalesced.hepta').read_bytes() and inv==json.loads((HERE/'SOURCE_INVENTORY.json').read_bytes()),'exact coalesced source regeneration mismatch')
 checked=assemble_program(src);functions={f['name']:f for f in checked.as_dict()['functions']};require(len(functions)==16 and sum(len(b['ops']) for f in functions.values() for b in f['blocks'])==353,'coalesced actual inventory')
 for key in PINS:
  prior=assemble_program(original(core,key,2))
  for f in prior.as_dict()['functions']:require(functions[f['name']]==f,'canonical prior body differs '+f['name'])
 blk=functions['binary64_mixed_bits']['blocks'];require(len(blk)==1,'exact wrapper block count');ops=blk[0]['ops'];actual_calls=[(o['attrs']['function'],o['args'],[v['name'] for v in o['out']]) for o in ops if o['op']=='call'];require(actual_calls==[('binary64_mul_bits',['a','b'],['p']),('binary64_add_bits',['p','c'],['s']),('binary64_sub_bits',['s','a'],['d']),('binary64_div_bits',['d','b'],['q']),('binary64_sqrt_bits',['magnitude'],['root'])] and ops[-2]['op']=='bit.and' and ops[-2]['args']==['q','mag_mask'] and ops[0]['attrs']=={'value':S-1} and blk[0]['term']=={'op':'ret','values':['root']},'actual wrapper flow mismatch')
 out.mkdir(mode=0o700);refs={};prior_records={}
 for key in PINS:
  mod,mp=read_module(core,key,out);raw=gzip.decompress(original(core,key,5));r=json.loads(raw);require(r['source']==pin(original(core,key,2)),'exact prior report source mismatch '+key)
  refs[key]=mod;prior_records[key]={'prior_source':pin(original(core,key,2)),'prior_qualifier':mp,'prior_raw_report':pin(raw),'prior_native_rows':r['actual_native_rows'],'prior_native_scalar_calls':r['actual_native_scalar_calls']}
 # Shared ELF verification body source is exactly the previous published
 # source slice, changed only by independently supplied export inventory.
 old=original(core,'add_sub',4);body=old[old.index(b'def elf('):old.index(b'def child(')]
 require((HERE/'elf_binding.py').read_bytes().endswith(body),'prior exact ELF binding source slice differs')
 obj=out/'binary64_coalesced.x86_64.o';shared=out/'binary64_coalesced.x86_64.so';arm=out/'binary64_coalesced.aarch64.o'
 image=emit_program_machine(checked);text,xi=eb.inspect_object(image.object_bytes,62);require(text==image.text_bytes and image.core_sha256==checked.sha256 and set(image.exports)==set(EXPORTS),'actual x64 emission identity')
 ol=[];sl=[];rr=compile_program_machine(image,program=checked,output=obj,kind='object',linker='/missing/no-linker',command_log=ol,timeout_seconds=20);require(obj.read_bytes()==image.object_bytes and not ol and rr['claims']['direct_machine_code'] and not rr['claims']['external_linker_used'] and all(not rr['claims'][k] for k in ('llvm_ir_used','llvm_codegen_used','assembler_used','rust_codegen_used','c_codegen_used','fallback_used')),'stock direct object claims differ')
 sr=compile_program_machine(image,program=checked,output=shared,kind='shared',linker='ld',command_log=sl,timeout_seconds=20);require(sr['claims']['direct_machine_code'] and sr['claims']['external_linker_used'] and not sr['claims']['assembler_used'],'stock linked claims differ');binding=eb.bind_linked_text(obj.read_bytes(),shared.read_bytes());syms=eb.inspect_symbols(shared.read_bytes())
 rows,names,data,st=eb.elf(shared.read_bytes(),62,3);lt=names.index('.text');anchor=next(v for v in eb.symbol_table(rows,names,data,st,'.dynsym') if v['name']==EXPORTS[0]);file_off=rows[lt][4];anchor_off=anchor['value']-rows[lt][3]
 negatives=[]
 for label,offset in [('wrong_nonrelocation_byte',file_off),('wrong_relocated_call_target',file_off+binding['original_relocations'][0]['object_text_offset'])]:
  b=bytearray(shared.read_bytes());b[offset]^=1
  try:eb.bind_linked_text(obj.read_bytes(),bytes(b))
  except ValueError as ex:negatives.append({'case':label,'actual_refusal':str(ex),'mutated_machine_executed':False})
  else:raise ValueError('link mutation not rejected')
 a64=emit_program_aarch64_direct(checked);at,ai=eb.inspect_object(a64.object_bytes,183);require(at==a64.text_bytes and a64.core_sha256==checked.sha256 and set(a64.exports)==set(EXPORTS),'actual A64 object mismatch');arm.write_bytes(a64.object_bytes)
 # Recreate each full prior oracle dataset, hash the bytes to the original
 # actual native report and write the original expected rows to one fixture.
 fixture=out/'fixture.bin';all_calls=0
 with fixture.open('xb') as f:
  f.write(b'HIA64COA')
  for key,mod in refs.items():
   values=[v for _,vs in mod.datasets() for v in vs];f.write(struct.pack('<Q',len(values)));h=hashlib.sha256();nb=0
   for v in values:
    if key=='add_sub':b=struct.pack('<4Q',*v,*mod.oracle_pair(*v))
    elif key=='sqrt':b=struct.pack('<2Q',v,mod.oracle(v))
    else:b=struct.pack('<3Q',*v,mod.oracle(*v))
    f.write(b);h.update(b);nb+=len(b)
   pr=prior_records[key];require(pr['prior_native_rows']=={'bytes':nb,'sha256':h.hexdigest()},'exact prior independent native rows differ '+key);pr['input_rows']=len(values);pr['scalar_calls']=len(values)*(2 if key=='add_sub' else 1);all_calls+=pr['scalar_calls'];del values;print('EXACT PRIOR REPLAY FIXTURE',key,pr['input_rows'],flush=True)
  def mix(a,b,c):
   product=refs['mul'].oracle(a,b);sumv=refs['add_sub'].oracle(product,c);diff=refs['add_sub'].oracle(sumv,a^S);q=refs['div'].oracle(diff,b);return refs['sqrt'].oracle(q&(S-1))
  groups,normal,wide=make_inputs();mixed=[v for _,vs in groups for v in vs];vm_values=mixed[:16]+groups[0][1][::1157]+groups[1][1][::997]+groups[2][1][::433];vm=[]
  for v in vm_values:
   result=execute_program(checked,EXPORTS[-1],list(v));require(result['status']=='returned' and result['result']==mix(*v),'actual mixed VM mismatch');vm.append((*v,result['result']))
  vm_bytes=b''.join(struct.pack('<4Q',*v) for v in vm)
  mixed_pins={}
  for label,values in [('mixed_correctness',mixed),('normal_timed',normal),('wide_timed',wide)]:
   f.write(struct.pack('<Q',len(values)));h=hashlib.sha256();nb=0
   for v in values:
    b=struct.pack('<4Q',*v,mix(*v));f.write(b);h.update(b);nb+=len(b)
   mixed_pins[label]={'rows':len(values),'packed':{'bytes':nb,'sha256':h.hexdigest()}}
 # Compile ONLY reference and observer with ordinary host tools. HIA text
 # already emitted by unchanged stock direct backend. Verify each reference
 # actually has all five hardware scalar operations, no FMA.
 gcc=Path(shutil.which('gcc')).resolve(strict=True);gxx=Path(shutil.which('g++')).resolve(strict=True);objdump=Path(shutil.which('objdump')).resolve(strict=True);rust_version=run([rust,'--version'])[0].decode().strip();require(rust_version.startswith('rustc 1.95.0 '),'Rust version differs')
 rso=out/'reference_rust.so';cso=out/'reference_cpp.so';obs=out/'observer'
 run([rust,'--edition=2024','--crate-type=cdylib','-C','opt-level=3','-C','panic=abort',HERE/'reference.rs','-o',rso],timeout=60)
 run([gxx,'-std=c++20','-O3','-fPIC','-shared','-fno-fast-math','-ffp-contract=off','-fno-math-errno',HERE/'reference.cpp','-o',cso],timeout=60)
 run([gcc,'-std=c11','-O2','-Wall','-Wextra','-Werror','-fno-fast-math',HERE/'observer.c','-ldl','-lm','-o',obs],timeout=60)
 hardware={}
 for label,path in [('Rust',rso),('CXX',cso)]:
  dis=run([objdump,'-d','--disassemble=binary64_mixed_bits',path])[0].decode();ops=re.findall(r'\b(?:v?mulsd|v?addsd|v?subsd|v?divsd|v?sqrtsd|v?fmadd\w*)\b',dis)
  require(set(ops)=={'mulsd','addsd','subsd','divsd','sqrtsd'} and len(ops)==5,'actual reference hardware FP operations differ '+label+' '+str(ops))
  sanitized=dis[dis.index('<binary64_mixed_bits>:'):];require(not any(x in sanitized for x in ('/workspace/','/home/','/tmp/')),'private path in disassembly')
  hardware[label]={'library':pin(path.read_bytes()),'hardware_scalar_opcodes':ops,'no_fma':True,'function_disassembly':sanitized}
 image_pins={p.name:pin(p.read_bytes()) for p in (shared,obj,arm,rso,cso,obs)}
 raw,stderr=run([obs,shared,rso,cso,fixture,file_off,len(text),anchor_off],timeout=120);require(not stderr,'unexpected observer stderr');require(all(pin(p.read_bytes())==image_pins[p.name] for p in (shared,obj,arm,rso,cso,obs)),'actual input image changed')
 lines=raw.decode().splitlines();require(lines[-1]=='PASS loaded_text_pre_post fp_controls_preserved','actual observer terminal missing')
 passes=[x for x in lines if x.startswith('PASS ') and x!=lines[-1]]
 require(passes==[f"PASS add_sub {prior_records['add_sub']['input_rows']} {prior_records['add_sub']['scalar_calls']}",f"PASS mul {prior_records['mul']['input_rows']} {prior_records['mul']['scalar_calls']}",f"PASS div {prior_records['div']['input_rows']} {prior_records['div']['scalar_calls']}",f"PASS sqrt {prior_records['sqrt']['input_rows']} {prior_records['sqrt']['scalar_calls']}",f'PASS mixed {len(mixed)} {3*len(mixed)}'],'actual observer original/mixed counts differ')
 env_line=next(x for x in lines if x.startswith('ENV '));require('rounding=RNE FTZ=0 DAZ=0' in env_line,'hardware rounding environment differs')
 samples=[]
 for line in lines:
  if line.startswith('TIME '):
   _,corpus,round_,order,armname,calls,cpu,wall,checksum=line.split();samples.append({'corpus':corpus,'round':int(round_),'order':int(order),'arm':armname,'calls':int(calls),'cpu_ns':int(cpu),'wall_ns':int(wall),'checksum_u64_hex':checksum})
 require(len(samples)==36,'actual timing 2*6*3 samples required')
 perf={}
 for corpus in ('normal','wide'):
  cs=[v for v in samples if v['corpus']==corpus];require(all(v['calls']==8192*(32 if v['arm']=='HIA' else 2048) for v in cs) and all(len({v['checksum_u64_hex'] for v in cs if v['arm']==arm})==1 for arm in ('HIA','Rust','CXX')) and len({v['checksum_u64_hex'] for v in cs if v['arm']!='HIA'})==1,'actual timing checksum or count differs')
  orders=[]
  for i in range(6):
   order=tuple(v['arm'] for v in sorted([v for v in cs if v['round']==i],key=lambda x:x['order']));require(len(order)==3 and set(order)=={'HIA','Rust','CXX'},'actual paired order mismatch');orders.append(order)
  require(len(set(orders))==6,'all six arm permutations required')
  med={name:statistics.median(v['cpu_ns']/v['calls'] for v in cs if v['arm']==name) for name in ('HIA','Rust','CXX')};paired={ref:[next(v['cpu_ns']/v['calls'] for v in cs if v['round']==i and v['arm']=='HIA')/next(v['cpu_ns']/v['calls'] for v in cs if v['round']==i and v['arm']==ref) for i in range(6)] for ref in ('Rust','CXX')};perf[corpus]={'median_process_cpu_ns_per_mixed_call':med,'actual_HIA_over_reference_paired_ratios':paired,'median_HIA_over_reference_ratio':{k:statistics.median(v) for k,v in paired.items()},'calls_per_arm_timed':{name:8192*(32 if name=='HIA' else 2048)*6 for name in ('HIA','Rust','CXX')},'actual_checksums_by_arm':{name:next(v['checksum_u64_hex'] for v in cs if v['arm']==name) for name in ('HIA','Rust','CXX')}}
 archive=out/'MACHINE_ARTIFACTS.zip';members={p.name:p.read_bytes() for p in (obj,shared,arm)}
 with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for k,b in sorted(members.items()):
   zi=zipfile.ZipInfo(k,(2026,12,24,0,0,0));zi.external_attr=0o100644<<16;zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 with zipfile.ZipFile(archive) as z:require({n:z.read(n) for n in z.namelist()}==members,'actual archive readback')
 _require_source_scope();require(not git(core,'status','--short'),'source changed')
 report={'schema':'hepta.audit.binary64-coalesced-workload-1549.v1','status':'ACTUAL_COALESCED_PRIOR_SCALAR_AND_MIXED_NATIVE_CORRECTNESS_AND_PAIRED_BENCHMARK_PASS','exact_core':CORE,'exact_tree':TREE,'actual_source':pin(src),'actual_verified_core':pin(checked.canonical_bytes),'actual_exact_canonical_prior_function_bodies':15,'actual_new_mixed_wrapper_call_flow':actual_calls,'actual_prior_full_dataset_replay':prior_records,'actual_prior_scalar_calls_total':all_calls,'actual_mixed_groups':{k:len(v) for k,v in groups},'actual_mixed_vm_calls':len(vm),'actual_mixed_vm_packed':pin(vm_bytes),'actual_mixed_native_fixture_groups':mixed_pins,'actual_mixed_correctness_calls_per_arm':len(mixed)+16384,'actual_fixture':pin(fixture.read_bytes()),'actual_direct_x64':xi,'actual_direct_a64_object_only':ai,'actual_link_binding':binding,'actual_link_negatives':negatives,'actual_loaded_entire_text_pre_post':binding['linked_text'],'actual_loaded_export_pins':{k:pin(v) for k,v in syms.items()},'actual_observer_pass_lines':passes,'actual_observer_environment':env_line,'actual_observer_stdout':pin(raw),'actual_observer_terminal':lines[-1],'actual_image_pins':image_pins,'actual_hardware_reference_code':hardware,'actual_rust_version':rust_version,'actual_gcc_version':run([gcc,'--version'])[0].decode().splitlines()[0],'actual_gxx_version':run([gxx,'--version'])[0].decode().splitlines()[0],'initial_timing_limit_observation':{'case':'same_32_repetitions_CPU_tick_resolution','normal_Rust_equal_cpu_ns':[1344933874,1344933874],'normal_Rust_wall_ns':[14623820395455,14623821673721],'wide_CXX_equal_cpu_ns':[2689537157,2689537157],'wide_CXX_wall_ns':[14625174650341,14625177358919],'observed_checksums_correct':True,'prior_attempt_complete_timing_qualified':False,'nondegenerate_FNV_accumulation_used_final':True},'actual_benchmark_samples':samples,'actual_paired_performance':perf,'actual_archive':pin(archive.read_bytes()),'artifact_members':{k:pin(v) for k,v in members.items()},'canonical_policy':'canonical positive qNaN after each FP op in all three arms; abs quotient clears sign before sqrt; same raw u64 ABI; RNE with FTZ/DAZ disabled','scope':'one mixed five-FP-operation scalar workload, physical local x86-64, same callable boundary and row order, arm-specific repetition counts to avoid observed clock granularity (HIA32, hardware2048), exact per-call normalization; no FMA, no machine-owner/installation; A64 object only in this coalesced experiment','typed_FP_ABI':False,'absolute_safety_proved':False,'universal_performance_claim':False}
 rw=wire(report);require(not any(x in rw for x in (b'/workspace/',b'/home/',b'/tmp/')),'private path in report');(out/'ACTUAL_COALESCED_BENCHMARK.json').write_bytes(rw);summary={k:v for k,v in report.items() if k not in ('actual_link_binding','actual_hardware_reference_code','actual_benchmark_samples')};summary['actual_report']=pin(rw);(out/'PUBLIC_SUMMARY.json').write_bytes(wire(summary));print(json.dumps({'actual_report':pin(rw),'prior_calls':all_calls,'mixed_vm':len(vm),'mixed_correctness_calls_per_arm':len(mixed)+16384,'perf':perf},sort_keys=True),flush=True)
if __name__=='__main__':main()
