#!/usr/bin/env python3
"""Actual stock HIA mixed packet producer, exact x64 ABI/FP canaries, same prior six-arm workload."""
import argparse,ctypes as C,fcntl,gzip,hashlib,importlib.util,json,os,platform,random,re,resource,statistics,struct,subprocess,sys,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from decode_mixed import pin,require,decode_x64,decode_a64,controls
from prove_mixed import prove
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04';PRIOR='d5bb880f08a168c916cda32fc13ca75b53c87d59';PREFIX='experiments/hia-binary64-coalesced-1549-20261224/';PACKET_PARENT='49765da3a3bfec834c7f4b8421827205740768d2'
EXPORTS=('mixed_units','mixed_unit');MASK=(1<<64)-1
ARMS=('PureHIA','PacketHIA','Rust','CXX','ScopedRust','ScopedCXX')
def wire(v):return (json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def git(r,*a):return subprocess.check_output(['git','-C',str(r),*a])
def run(cmd,t=60,pass_fds=()):
 p=subprocess.run([str(v) for v in cmd],capture_output=True,timeout=t,pass_fds=pass_fds);require(p.returncode==0,'actual command failed '+p.stderr.decode(errors='replace')[-700:]+' stdout tail '+p.stdout.decode(errors='replace')[-400:]);return p.stdout,p.stderr
def seal(b):
 fd=os.memfd_create('hia-mixed-fp-local-test',os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING)
 try:
  require(os.write(fd,b)==len(b),'sealed write');fcntl.fcntl(fd,getattr(fcntl,'F_ADD_SEALS',1033),0xf);require(fcntl.fcntl(fd,getattr(fcntl,'F_GET_SEALS',1034))&0xf==0xf and os.pread(fd,len(b),0)==b,'actual immutable byte custody');return fd
 except BaseException:os.close(fd);raise
def mixed_groups(fixture,prior):
 with fixture.open('rb') as f:
  require(f.read(8)==b'HIA64COA','prior magic')
  for key,width in [('add_sub',32),('mul',24),('div',24),('sqrt',16)]:
   n=struct.unpack('<Q',f.read(8))[0];v=prior['actual_prior_full_dataset_replay'][key];require(n==v['input_rows'],'prior scalar count')
   h=hashlib.sha256(f.read(n*width)).hexdigest();require(h==v['prior_native_rows']['sha256'],'prior scalar packed identity')
  for label in ('mixed_correctness','normal_timed','wide_timed'):
   n=struct.unpack('<Q',f.read(8))[0];raw=f.read(n*32);require({'rows':n,'packed':pin(raw)}==prior['actual_mixed_native_fixture_groups'][label],'prior exact mixed row identity differs '+label);yield label,list(struct.iter_unpack('<4Q',raw))
  require(not f.read(1),'unexpected fixture suffix')
def main():
 p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path,required=True);p.add_argument('--z3-package',type=Path,required=True);p.add_argument('--rustc',type=Path,required=True);p.add_argument('--prior-dir',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 core=a.hepta.resolve(strict=True);zroot=a.z3_package.resolve(strict=True);rust=a.rustc.resolve(strict=True);pd=a.prior_dir.resolve(strict=True);out=a.output.absolute()
 require(out.parent.resolve(strict=True)==out.parent and not out.exists() and not out.is_relative_to(core),'fresh output');require(git(core,'rev-parse','HEAD').decode().strip()==CORE and git(core,'rev-parse','HEAD^{tree}').decode().strip()==TREE and not git(core,'status','--short'),'exact clean stock source');require(platform.system()=='Linux' and platform.machine()=='x86_64','actual native x64 host required')
 raw_prior=git(core,'show',PRIOR+':'+PREFIX+'ACTUAL_COALESCED_BENCHMARK.json');prior=json.loads(raw_prior);require((pd/'ACTUAL_COALESCED_BENCHMARK.json').read_bytes()==raw_prior,'prior local/remote report differs');fixture=pd/'fixture.bin';require(pin(fixture.read_bytes())==prior['actual_fixture'],'exact #1633 fixture differs')
 old_paths=[pd/'binary64_coalesced.x86_64.so',pd/'reference_rust.so',pd/'reference_cpp.so']
 for path in old_paths:require(pin(path.read_bytes())==prior['actual_image_pins'][path.name],'exact old benchmark library differs '+path.name)
 sys.path[:0]=[str(core),str(zroot)];import z3 as z;require(z.get_version_string()=='4.15.4','solver version')
 from hepta.hia_agent_assembly import assemble_program
 from hepta.hia_program_runtime import execute_program
 from hepta.hia_program_native import emit_program_machine,compile_program_machine
 from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
 from hepta.hia_machine_elf import write_elf_object as x64_elf
 from hepta.hia_machine_aarch64_elf import write_elf_object as a64_elf
 from hepta.hia_safe_core_leaf_elf import bind_scalar_leaf_artifact
 from tools.check_hia_agent_schema_sources import _require_source_scope
 _require_source_scope();src=(HERE/'mixed_emit.hepta').read_bytes();checked=assemble_program(src);require(set(checked.as_dict()['exports'])==set(EXPORTS),'exact producer exports')
 out.mkdir(mode=0o700);x=out/'prior_elf_binding.py';x.write_bytes(git(core,'show',PRIOR+':'+PREFIX+'elf_binding.py'));sp=importlib.util.spec_from_file_location('old_elf',x);eb=importlib.util.module_from_spec(sp);sp.loader.exec_module(eb);eb.EXPORTS=EXPORTS
 obj=out/'mixed_emitter.x86_64.o';shared=out/'mixed_emitter.x86_64.so';im=emit_program_machine(checked);ol=[];sl=[];rr=compile_program_machine(im,program=checked,output=obj,kind='object',linker='/missing/no-linker',command_log=ol,timeout_seconds=20);require(not ol and rr['claims']['direct_machine_code'] and obj.read_bytes()==im.object_bytes and all(not rr['claims'][k] for k in ('llvm_ir_used','llvm_codegen_used','assembler_used','rust_codegen_used','c_codegen_used','fallback_used')),'actual direct producer object differs');sr=compile_program_machine(im,program=checked,output=shared,kind='shared',linker='ld',command_log=sl,timeout_seconds=20);require(sr['claims']['direct_machine_code'] and sr['claims']['external_linker_used'] and not sr['claims']['assembler_used'],'actual producer linked claim differs')
 bind=eb.bind_linked_text(obj.read_bytes(),shared.read_bytes());rows,names,data,st=eb.elf(shared.read_bytes(),62,3);text=data(names.index('.text'));anchor=next(v for v in eb.symbol_table(rows,names,data,st,'.dynsym') if v['name']==EXPORTS[0]);lib=C.CDLL(str(shared));n=getattr(lib,EXPORTS[0]);u=getattr(lib,EXPORTS[1]);n.argtypes=[C.c_uint64];n.restype=C.c_uint64;u.argtypes=[C.c_uint64]*2;u.restype=C.c_uint64
 addr=C.cast(n,C.c_void_p).value-(anchor['value']-rows[names.index('.text')][3]);require(C.string_at(addr,len(text))==text,'full actual emitter loaded text differs')
 decoded={};packets={};producer_rows=[];negatives=[]
 def both(name,args,fn):
  r=execute_program(checked,name,args);v=fn(*args);require(r['status']=='returned' and r['result']==v,'actual stock VM/native unit differs');producer_rows.append((name,args,v));return v
 for t,tn,dec in [(0,'x86_64',decode_x64),(1,'aarch64',decode_a64)]:
  count=both('mixed_units',[t],n);require(count==(124 if t==0 else 27),'actual packet length differs');units=[both('mixed_unit',[t,i],u) for i in range(count)];require(all(0<=v<(256 if t==0 else 1<<32) for v in units),'actual unit range')
  raw=bytes(units) if t==0 else struct.pack('<27I',*units);packets[tn]=raw;decoded[tn]=dec(raw);negatives.extend({'target':tn,**v} for v in controls(raw,tn))
  for i in (count,count+1,MASK):require(both('mixed_unit',[t,i],u)==MASK,'invalid index refusal')
 for t in (2,MASK):require(both('mixed_units',[t],n)==0 and both('mixed_unit',[t,0],u)==MASK,'invalid target refusal')
 require(len(producer_rows)==163 and C.string_at(addr,len(text))==text,'actual producer rows/text differs');ae=emit_program_aarch64_direct(checked);ap=out/'mixed_emitter.aarch64.o';ap.write_bytes(ae.object_bytes)
 proof=prove(z,checked,decoded);pr=wire(proof);(out/'ACTUAL_PROOF.json.gz').write_bytes(gzip.compress(pr,compresslevel=9,mtime=0));print('PRODUCER',len(producer_rows),'PROOF_UNSAT',len(proof['actual_UNSAT_queries']),'DECODER_NEGATIVE',len(negatives),flush=True)
 # Closed scalar leaf layout guard, independent exact decoder; no generic
 # user-provided bytes or execution profile is admitted.
 export='binary64_mixed_bits';raw=packets['x86_64'];ob=x64_elf(raw,[{'name':export,'offset':0,'size':len(raw),'global':True}],[],text_alignment=16);po=out/'mixed_packet.x86_64.o';ps=out/'mixed_packet.x86_64.so';po.write_bytes(ob);run(['ld','-m','elf_x86_64','-shared','-z','defs','-z','noexecstack','-z','relro','-z','now','--build-id=none','--hash-style=both',po,'-o',ps]);final=ps.read_bytes();bd=bind_scalar_leaf_artifact(ob,final,export);require(bd['text']==raw and decode_x64(bd['text'])==decoded['x86_64'],'actual packet original byte layout differs')
 mutated=bytearray(final);mutated[bd['binding']['linked_text_file_offset']]^=1
 try:bind_scalar_leaf_artifact(ob,bytes(mutated),export)
 except ValueError as e:ln={'actual_refusal':str(e),'mutant_executed':False}
 else:raise ValueError('changed linked packet admitted')
 ar=packets['aarch64'];ao=out/'mixed_packet.aarch64.o';ao.write_bytes(a64_elf(ar,[{'name':export,'offset':0,'size':len(ar),'global':True}],[],text_alignment=16))
 # Build new scoped comparators and test callers only. Prior unscoped
 # hardware libraries are re-used exactly, as is the prior pure HIA object.
 rso=out/'scoped_rust.so';cso=out/'scoped_cpp.so';obs=out/'observer_x64.so';bench=out/'benchmark'
 rv=run([rust,'--version'])[0].decode().strip();require(rv.startswith('rustc 1.95.0 '),'exact Rust compiler version')
 run([rust,'--edition=2024','--crate-type=cdylib','-C','opt-level=3','-C','panic=abort',HERE/'reference_scoped.rs','-o',rso]);run(['g++','-std=c++20','-O3','-fPIC','-shared','-fno-fast-math','-ffp-contract=off','-fno-math-errno',HERE/'reference_scoped.cpp','-o',cso]);run(['gcc','-shared','-fPIC','-O2','-fomit-frame-pointer','-msse2','-fno-fast-math','-Wall','-Wextra','-Werror',HERE/'observer_x64.c','-o',obs]);run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-fno-fast-math',HERE/'benchmark.c','-ldl','-lm','-o',bench])
 hardware={}
 for label,path in [('ScopedRust',rso),('ScopedCXX',cso)]:
  dis=run(['objdump','-d','--disassemble='+export,path])[0].decode();dis=dis[dis.index('<'+export+'>:'):];ops=re.findall(r'\b(?:stmxcsr|ldmxcsr|v?mulsd|v?addsd|v?subsd|v?divsd|v?sqrtsd|v?fmadd\w*)\b',dis)
  require(ops==['stmxcsr','ldmxcsr','mulsd','addsd','subsd','divsd','sqrtsd','ldmxcsr'],'actual scoped compiler FP/environment instruction order differs '+label+' '+str(ops));require(not any(x in dis for x in ('/workspace/','/home/','/tmp/')),'private disassembly path');hardware[label]={'object':pin(path.read_bytes()),'actual_instruction_sequence':ops,'function_disassembly':dis}
 observer=C.CDLL(str(obs));observer.supported_mxcsr_mask.argtypes=[];observer.supported_mxcsr_mask.restype=C.c_uint32;mask=observer.supported_mxcsr_mask()
 modes=[v for v in [0x1f80,0x3f80,0x5f80,0x7f80,0x9fc0,0x1f9f,0xdfc0|0x3f,0,0x6000]+([0x1f80|(mask&~0xffff)] if mask&~0xffff else []) if not v&~mask];require(0 in modes and len(modes)>=6,'supported actual MXCSR modes')
 class Obs(C.Structure):_fields_=[('result',C.c_uint64),('sp_before',C.c_uint64),('sp_after',C.c_uint64),('gpr_ok',C.c_uint64),('before',C.c_uint32),('after',C.c_uint32),('original',C.c_uint32),('restored',C.c_uint32)]
 Native=C.CFUNCTYPE(C.c_uint64,C.c_uint64,C.c_uint64,C.c_uint64);observer.observe_leaf.argtypes=[Native,C.c_uint64,C.c_uint64,C.c_uint64,C.c_uint32,C.POINTER(Obs)];observer.observe_leaf.restype=C.c_int
 resource.setrlimit(resource.RLIMIT_CPU,(100,100));resource.setrlimit(resource.RLIMIT_AS,(512<<20,512<<20));resource.setrlimit(resource.RLIMIT_CORE,(0,0));resource.setrlimit(resource.RLIMIT_NOFILE,(64,64))
 fd=seal(final);mp=C.CDLL('/proc/self/fd/'+str(fd));fn=Native((export,mp));ptr=C.cast(fn,C.c_void_p).value;require(C.string_at(ptr,len(raw))==raw,'actual packet loaded text differs');rx=next((line.split()[1] for line in Path('/proc/self/maps').read_text().splitlines() if (lambda v:v[0]<=ptr and ptr+len(raw)<=v[1])([int(x,16) for x in line.split()[0].split('-')])),None);require(rx and rx[0]=='r' and rx[1]!='w' and rx[2]=='x','actual packet RX mapping')
 lsr=C.CDLL(str(rso));lsc=C.CDLL(str(cso));scoped={'PacketHIA':fn,'ScopedRust':Native((export,lsr)),'ScopedCXX':Native((export,lsc))}
 stats={name:{'base':0,'canary':0,'digest':hashlib.sha256()} for name in scoped};abi=Obs();j=0
 for label,values in mixed_groups(fixture,prior):
  for aa,bb,cc,want in values:
   sample=j<1024 or j%512==0
   for name,func in scoped.items():
    for mode in modes if sample else (0x1f80,):
     rc=observer.observe_leaf(func,aa,bb,cc,mode,C.byref(abi));require(rc==0 and abi.result==want and abi.before==mode==abi.after and abi.original==abi.restored and abi.sp_before==abi.sp_after and abi.gpr_ok==1,'actual mixed result/ABI/environment differs '+str((name,j,mode,hex(want),hex(abi.result))))
     rec=stats[name];rec['base']+=mode==0x1f80;rec['canary']+=mode!=0x1f80;rec['digest'].update(struct.pack('<6Q',aa,bb,cc,want,abi.before,abi.after))
   j+=1
 for rec in stats.values():rec['digest']=rec['digest'].hexdigest()
 require(j==88061 and C.string_at(ptr,len(raw))==raw,'actual full mixed input count/packet text differs')
 print('ACTUAL_SCOPED_ABI',j,stats,flush=True)
 # Exact prior three images and new sealed packet; benchmark same rows and
 # normalized per-call timings. Scoped comparators are separate stronger
 # like-for-like environment-preserving references.
 allpaths=[old_paths[0],Path('/proc/self/fd/'+str(fd)),old_paths[1],old_paths[2],rso,cso];image_pins={name:pin(path.read_bytes()) for name,path in zip(ARMS,allpaths)}
 stdout,stderr=run([bench,*allpaths,fixture,bd['binding']['linked_text_file_offset'],len(raw)],t=150,pass_fds=(fd,));require(not stderr,'actual benchmark unexpected stderr');lines=stdout.decode().splitlines();require(lines[0]=='PASS mixed 71677 430062' and lines[-1]=='PASS packet_loaded_text_pre_post fp_controls_preserved','actual benchmark terminal/count differs')
 env_line=lines[1];require('RNE FTZ=0 DAZ=0' in env_line,'benchmark actual FP modes differ')
 samples=[]
 for line in lines[2:-1]:
  v=line.split();require(v[0]=='TIME','unexpected timing line');_,corpus,r,slot,arm,calls,cpu,wall,checksum=v;samples.append({'corpus':corpus,'round':int(r),'slot':int(slot),'arm':arm,'calls':int(calls),'cpu_ns':int(cpu),'wall_ns':int(wall),'checksum_u64_hex':checksum})
 require(len(samples)==72,'two corpus six balanced rounds six arms')
 perf={}
 for corpus in ('normal','wide'):
  cs=[v for v in samples if v['corpus']==corpus];require(all(v['calls']==8192*(32 if v['arm']=='PureHIA' else 2048) for v in cs),'actual measured calls differ');require(len({v['checksum_u64_hex'] for v in cs if v['arm']!='PureHIA'})==1 and len({v['checksum_u64_hex'] for v in cs if v['arm']=='PureHIA'})==1,'actual measured checksum differs')
  for armname in ARMS:require(sorted(v['slot'] for v in cs if v['arm']==armname)==list(range(6)),'actual balanced order differs')
  med={name:statistics.median(v['cpu_ns']/v['calls'] for v in cs if v['arm']==name) for name in ARMS}
  ratios={name:[next(v['cpu_ns']/v['calls'] for v in cs if v['round']==r and v['arm']=='PacketHIA')/next(v['cpu_ns']/v['calls'] for v in cs if v['round']==r and v['arm']==name) for r in range(6)] for name in ARMS if name!='PacketHIA'}
  perf[corpus]={'actual_median_CPU_ns_per_mixed_call':med,'actual_packet_over_arm_paired_ratios':ratios,'actual_median_paired_packet_over_arm_ratio':{k:statistics.median(v) for k,v in ratios.items()},'actual_calls_per_arm':{k:8192*(32 if k=='PureHIA' else 2048)*6 for k in ARMS}}
 require(all(pin(path.read_bytes())==image_pins[name] for name,path in zip(ARMS,allpaths)) and C.string_at(ptr,len(raw))==raw,'actual benchmark loaded images changed');os.close(fd)
 artifacts={p.name:p.read_bytes() for p in (obj,shared,ap,po,ps,ao)}
 archive=out/'MACHINE_ARTIFACTS.zip'
 with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as zz:
  for name,b in sorted(artifacts.items()):
   zi=zipfile.ZipInfo(name,(2026,12,24,0,0,0));zi.external_attr=0o100644<<16;zi.compress_type=zipfile.ZIP_DEFLATED;zz.writestr(zi,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 with zipfile.ZipFile(archive) as zz:require({n:zz.read(n) for n in zz.namelist()}==artifacts,'archive readback differs')
 _require_source_scope();require(not git(core,'status','--short'),'stock source changed')
 report={'schema':'hepta.audit.binary64-mixed-hardware-packet-1549.v1','status':'ACTUAL_MIXED_HARDWARE_PACKET_SOURCE_X64_ABI_AND_BALANCED_BENCHMARK_PASS','exact_core':CORE,'exact_tree':TREE,'exact_packet_parent':PACKET_PARENT,'exact_prior_coalesced_head':PRIOR,'actual_prior_report':pin(raw_prior),'actual_fixture':pin(fixture.read_bytes()),'actual_source':pin(src),'actual_verified_core':pin(checked.canonical_bytes),'actual_producer_vm_and_x64_calls_each':len(producer_rows),'actual_producer_rows':pin(wire(producer_rows)),'actual_producer_x64_link_binding':bind,'actual_producer_x64_loaded_text_pre_post':pin(text),'actual_producer_A64_object_only':pin(ae.object_bytes),'actual_decoded_packets':decoded,'actual_proof_report':pin(pr),'actual_proof_count':len(proof['actual_UNSAT_queries']),'actual_packet_decoder_negative_controls':negatives,'actual_x64_packet_layout_binding':bd['binding'],'actual_x64_packet_sealed_loaded_RX':rx,'actual_x64_packet_loaded_text_pre_post':pin(raw),'actual_x64_packet_link_negative':ln,'actual_A64_packet_object_only':pin(ao.read_bytes()),'actual_x64_supported_mxcsr_mask':mask,'actual_x64_modes':modes,'actual_x64_scoped_result_ABI':stats,'actual_scoped_reference_hardware_instruction_order':hardware,'actual_prior_unscoped_references_preserved':{k:pin(v.read_bytes()) for k,v in zip(('PureHIA','Rust','CXX'),old_paths)},'actual_mixed_correctness_per_all_six_arms':88061,'actual_benchmark_image_pins':image_pins,'actual_benchmark_scope':'same #1633 raw-bit mixed workload and row order, six balanced Latin-square rotations, exact same callable boundary; pure32 / other2048 repeats; scoped references save/restore same environment, old references deliberately unscoped; per-call CPU/wall values','actual_benchmark_observer_environment':env_line,'actual_benchmark_samples':samples,'actual_paired_performance':perf,'actual_benchmark_stdout':pin(stdout),'actual_benchmark_terminal':lines[-1],'actual_archive':pin(archive.read_bytes()),'artifact_members':{k:pin(v) for k,v in artifacts.items()},'actual_rust_version':rv,'typed_FP_admission':False,'whole_ISA_or_silicon_proof':False,'production_or_owner_authority':False,'universal_performance_claim':False}
 rw=wire(report);require(not any(x in rw for x in (b'/workspace/',b'/home/',b'/tmp/')),'private path in report');(out/'ACTUAL_MIXED_REPORT.json').write_bytes(rw);print(json.dumps({'actual_report':pin(rw),'stats':stats,'performance':perf},sort_keys=True),flush=True)
if __name__=='__main__':main()
