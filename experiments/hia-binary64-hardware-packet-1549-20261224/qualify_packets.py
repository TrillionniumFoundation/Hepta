#!/usr/bin/env python3
"""Actual stock HIA finite packet producer and exact local x64 arithmetic consumer."""
import argparse,ctypes as C,fcntl,gzip,hashlib,importlib.util,json,os,platform,resource,struct,subprocess,sys,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from decode import NAMES,pin,require,decode_x64,decode_a64,controls
from prove import prove
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04'
PRIOR='d5bb880f08a168c916cda32fc13ca75b53c87d59';PREFIX='experiments/hia-binary64-coalesced-1549-20261224/'
EXPORTS=('packet_units','packet_unit')
MASK=(1<<64)-1
def wire(v):return (json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def git(root,*a):return subprocess.check_output(['git','-C',str(root),*a])
def run(cmd,t=40):
 r=subprocess.run([str(v) for v in cmd],capture_output=True,timeout=t);require(r.returncode==0,'actual command failed '+r.stderr.decode(errors='replace')[-500:]);return r.stdout
def sealed_image(data):
 # Local immutable test image, identical to the existing finite arithmetic
 # experiment's kernel write/grow/shrink/seal and byte readback contract.
 fd=os.memfd_create('hia-fp-packet-local-test',os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING)
 try:
  require(os.write(fd,data)==len(data),'short local sealed image write')
  seals=0xf;fcntl.fcntl(fd,getattr(fcntl,'F_ADD_SEALS',1033),seals);require(fcntl.fcntl(fd,getattr(fcntl,'F_GET_SEALS',1034))&seals==seals and os.pread(fd,len(data),0)==data,'local sealed byte identity differs')
  return fd
 except BaseException:os.close(fd);raise
def fixture_rows(fixture,report):
 # First four exact original mathematical oracle groups. Each complete
 # expected row hash is equal to the immutable prior actual native report.
 with fixture.open('rb') as f:
  require(f.read(8)==b'HIA64COA','prior fixture magic')
  for key,fmt in [('add_sub','<4Q'),('mul','<3Q'),('div','<3Q'),('sqrt','<2Q')]:
   n=struct.unpack('<Q',f.read(8))[0];want=report['actual_prior_full_dataset_replay'][key];size=struct.calcsize(fmt);h=hashlib.sha256();require(n==want['input_rows'],'prior row count differs')
   for j in range(n):
    raw=f.read(size);require(len(raw)==size,'prior fixture truncated');h.update(raw);row=struct.unpack(fmt,raw)
    if key=='add_sub':yield 'add',j,row[0],row[1],row[2];yield 'sub',j,row[0],row[1],row[3]
    elif key=='sqrt':yield 'sqrt',j,row[0],0,row[1]
    else:yield key,j,*row
   require({'bytes':n*size,'sha256':h.hexdigest()}==want['prior_native_rows'],'prior mathematical+native packed row identity differs')
def main():
 p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path,required=True);p.add_argument('--z3-package',type=Path,required=True);p.add_argument('--fixture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 core=a.hepta.resolve(strict=True);zroot=a.z3_package.resolve(strict=True);fixture=a.fixture.resolve(strict=True);out=a.output.absolute();require(out.parent.resolve(strict=True)==out.parent and not out.exists() and not out.is_relative_to(core),'fresh output required');require(git(core,'rev-parse','HEAD').decode().strip()==CORE and git(core,'rev-parse','HEAD^{tree}').decode().strip()==TREE and not git(core,'status','--short'),'exact clean stock source');require(platform.system()=='Linux' and platform.machine()=='x86_64','actual x64 host required')
 prior_raw=git(core,'show',PRIOR+':'+PREFIX+'ACTUAL_COALESCED_BENCHMARK.json');prior=json.loads(prior_raw);require(pin(fixture.read_bytes())==prior['actual_fixture'],'exact prior complete mathematical+native fixture differs')
 sys.path[:0]=[str(core),str(zroot)];import z3 as z;require(z.get_version_string()=='4.15.4','solver version differs')
 from hepta.hia_agent_assembly import assemble_program
 from hepta.hia_program_runtime import execute_program
 from hepta.hia_program_native import emit_program_machine,compile_program_machine
 from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
 from hepta.hia_machine_elf import write_elf_object as x64_elf
 from hepta.hia_machine_aarch64_elf import write_elf_object as a64_elf
 from hepta.hia_safe_core_leaf_elf import bind_scalar_leaf_artifact
 from tools.check_hia_agent_schema_sources import _require_source_scope
 _require_source_scope();src=(HERE/'packet_emit.hepta').read_bytes();checked=assemble_program(src);require(set(checked.as_dict()['exports'])==set(EXPORTS),'actual packet producer exports differ')
 out.mkdir(mode=0o700);x=out/'original_elf_binding.py';x.write_bytes(git(core,'show',PRIOR+':'+PREFIX+'elf_binding.py'));spec=importlib.util.spec_from_file_location('prior_elf',x);eb=importlib.util.module_from_spec(spec);spec.loader.exec_module(eb);eb.EXPORTS=EXPORTS
 obj=out/'packet_emitter.x86_64.o';shared=out/'packet_emitter.x86_64.so';im=emit_program_machine(checked);ol=[];sl=[]
 rr=compile_program_machine(im,program=checked,output=obj,kind='object',linker='/missing/no-linker',command_log=ol,timeout_seconds=20);require(not ol and rr['claims']['direct_machine_code'] and obj.read_bytes()==im.object_bytes and all(not rr['claims'][k] for k in ('llvm_ir_used','llvm_codegen_used','assembler_used','rust_codegen_used','c_codegen_used','fallback_used')),'actual emitter direct object differs')
 sr=compile_program_machine(im,program=checked,output=shared,kind='shared',linker='ld',command_log=sl,timeout_seconds=20);require(sr['claims']['direct_machine_code'] and sr['claims']['external_linker_used'] and not sr['claims']['assembler_used'],'actual emitter linked claim differs');ebind=eb.bind_linked_text(obj.read_bytes(),shared.read_bytes());esym=eb.inspect_symbols(shared.read_bytes());elrows,elnames,eldata,elst=eb.elf(shared.read_bytes(),62,3);text=eldata(elnames.index('.text'));anchor=next(v for v in eb.symbol_table(elrows,elnames,eldata,elst,'.dynsym') if v['name']==EXPORTS[0]);lib=C.CDLL(str(shared));n=getattr(lib,EXPORTS[0]);u=getattr(lib,EXPORTS[1]);n.argtypes=[C.c_uint64]*2;n.restype=C.c_uint64;u.argtypes=[C.c_uint64]*3;u.restype=C.c_uint64
 addr=C.cast(n,C.c_void_p).value-(anchor['value']-elrows[elnames.index('.text')][3]);require(C.string_at(addr,len(text))==text,'actual full producer loaded text differs')
 emitted={};emitter_rows=[];negatives=[];decoded={};producer_calls=0;vm_calls=0
 def both(name,args,fn):
  nonlocal producer_calls,vm_calls
  r=execute_program(checked,name,args);actual=fn(*args);producer_calls+=1;vm_calls+=1;require(r['status']=='returned' and r['result']==actual,'complete actual stock VM/native packet producer differs');emitter_rows.append((name,args,actual));return actual
 for target,tname,dec in [(0,'x86_64',decode_x64),(1,'aarch64',decode_a64)]:
  emitted[tname]={};decoded[tname]={}
  for op,name in enumerate(NAMES):
   count=both('packet_units',[target,op],n);require(count==(82 if target==0 else 17),'actual packet length differs')
   units=[both('packet_unit',[target,op,i],u) for i in range(count)];require(all(0<=v<(256 if target==0 else 1<<32) for v in units),'actual packet unit out of range');raw=bytes(units) if target==0 else struct.pack('<17I',*units)
   emitted[tname][name]=raw;decoded[tname][name]=dec(raw,name);negatives.extend({'target':tname,'op':name,**c} for c in controls(raw,tname,name))
   for i in (count,count+1,MASK):require(both('packet_unit',[target,op,i],u)==MASK,'invalid index not refused')
 for target,op in [(2,0),(MASK,0),(0,5),(1,5),(0,MASK),(MASK,MASK)]:
  require(both('packet_units',[target,op],n)==0 and both('packet_unit',[target,op,0],u)==MASK,'invalid selector not refused')
 require(C.string_at(addr,len(text))==text,'actual producer loaded text changed')
 arm_emitter=emit_program_aarch64_direct(checked);(out/'packet_emitter.aarch64.o').write_bytes(arm_emitter.object_bytes)
 proof=prove(z,checked,decoded);pr=wire(proof);(out/'ACTUAL_PROOF.json.gz').write_bytes(gzip.compress(pr,compresslevel=9,mtime=0));print('ACTUAL_HIA_PRODUCER',producer_calls,'VM',vm_calls,'SMT',len(proof['actual_UNSAT_queries']),'packet_decoder_negatives',len(negatives),flush=True)
 # Explicit typed admission controls on unchanged stock parser.
 ordinary={}
 for typ in ('u64','f32','f64','vec4f32'):
  probe=f'hia-asm.v2 hepta.hia.program.v9 fp_probe\nexports(entry)\nfn entry(x:{typ}) -> ({typ}) effects() entry(start)\nblock start(*)\n  ret(x)\nend\n'
  try:v=assemble_program(probe)
  except ValueError as e:require(typ!='u64' and 'E_HIA_TYPE' in str(e),'ordinary type refusal differs');ordinary[typ]={'accepted':False,'reason':str(e)}
  else:require(typ=='u64','ordinary typed FP admission changed');ordinary[typ]={'accepted':True,'core_sha256':v.sha256}
 # Every consumer is one closed zero-import/zero-relocation leaf; reuse
 # the original independent scalar ELF layout binder for byte custody only.
 consumers={};objects={};fns={};fds=[];libs=[]
 obs=out/'observer_x64.so';run(['gcc','-shared','-fPIC','-O2','-fomit-frame-pointer','-msse2','-fno-fast-math','-Wall','-Wextra','-Werror',HERE/'observer_x64.c','-o',obs])
 observer=C.CDLL(str(obs));observer.supported_mxcsr_mask.argtypes=[];observer.supported_mxcsr_mask.restype=C.c_uint32
 mask=observer.supported_mxcsr_mask();modes=[v for v in [0x1f80,0x3f80,0x5f80,0x7f80,0x9fc0,0x1f9f,0xdfc0|0x3f,0,0x6000]+([0x1f80|(mask&~0xffff)] if mask&~0xffff else []) if not v&~mask];require(0x1f80 in modes and 0 in modes and len(modes)>=6,'expected host-supported mode canaries')
 class Obs(C.Structure):
  _fields_=[('result',C.c_uint64),('sp_before',C.c_uint64),('sp_after',C.c_uint64),('gpr_ok',C.c_uint64),('before',C.c_uint32),('after',C.c_uint32),('original',C.c_uint32),('restored',C.c_uint32)]
 Native=C.CFUNCTYPE(C.c_uint64,C.c_uint64,C.c_uint64)
 observer.observe_leaf.argtypes=[Native,C.c_uint64,C.c_uint64,C.c_uint32,C.POINTER(Obs)];observer.observe_leaf.restype=C.c_int
 # Private diagnostic process resource bounds before actual consumer loads.
 resource.setrlimit(resource.RLIMIT_CPU,(90,90));resource.setrlimit(resource.RLIMIT_AS,(512<<20,512<<20));resource.setrlimit(resource.RLIMIT_CORE,(0,0));resource.setrlimit(resource.RLIMIT_NOFILE,(64,64))
 for name in NAMES:
  export='fp_'+name+'_bits';raw=emitted['x86_64'][name];ob=x64_elf(raw,[{'name':export,'offset':0,'size':len(raw),'global':True}],[],text_alignment=16)
  opath=out/(export+'.x86_64.o');spath=out/(export+'.x86_64.so');opath.write_bytes(ob);run(['ld','-m','elf_x86_64','-shared','-z','defs','-z','noexecstack','-z','relro','-z','now','--build-id=none','--hash-style=both',opath,'-o',spath]);final=spath.read_bytes();bd=bind_scalar_leaf_artifact(ob,final,export);require(bd['text']==raw,'original closed leaf layout binding differs');decode_x64(bd['text'],name)
  mutated=bytearray(final);mutated[bd['binding']['linked_text_file_offset']]^=1
  try:bind_scalar_leaf_artifact(ob,bytes(mutated),export)
  except ValueError as ex:link_negative={'actual_refusal':str(ex),'mutant_executed':False}
  else:raise ValueError('wrong linked leaf accepted')
  fd=sealed_image(final);fds.append(fd);cl=C.CDLL('/proc/self/fd/'+str(fd));libs.append(cl);fn=Native((export,cl));ptr=C.cast(fn,C.c_void_p).value;require(C.string_at(ptr,len(raw))==raw,'actual consumer loaded text differs')
  maprow=next((line.split()[1] for line in Path('/proc/self/maps').read_text().splitlines() if (lambda spans:spans[0]<=ptr and ptr+len(raw)<=spans[1])([int(v,16) for v in line.split()[0].split('-')])),None);require(maprow and maprow[0]=='r' and maprow[1]!='w' and maprow[2]=='x','actual consumer RX required')
  fns[name]=(fn,ptr,raw);consumers[name]={'object':pin(ob),'linked':pin(final),'layout_binding':bd['binding'],'actual_sealed':True,'actual_loaded_RX':maprow,'link_mutation':link_negative};objects[opath.name]=ob;objects[spath.name]=final
  ar=emitted['aarch64'][name];ap=out/(export+'.aarch64.o');aob=a64_elf(ar,[{'name':export,'offset':0,'size':len(ar),'global':True}],[],text_alignment=16);ap.write_bytes(aob);objects[ap.name]=aob;consumers[name]['A64_object_only']=pin(aob)
 # Reconstructed actual original fixture is checked group-by-group.
 stats={name:{'base_calls':0,'canary_calls':0,'actual_rows_sha':hashlib.sha256()} for name in NAMES};abi=Obs();effectives={m:{'actual_before':m,'actual_after':m,'calls':0} for m in modes}
 for name,j,aa,bb,want in fixture_rows(fixture,prior):
  fn,ptr,raw=fns[name];sample=j< (38 if name=='sqrt' else 1444) or j%1024==0
  for chosen in modes if sample else (0x1f80,):
   rc=observer.observe_leaf(fn,aa,bb,chosen,C.byref(abi));require(rc==0 and abi.result==want and abi.before==chosen==abi.after and abi.original==abi.restored and abi.sp_before==abi.sp_after and abi.gpr_ok==1,'actual hardware FP result/ABI/environment differs '+str((name,j,chosen,hex(aa),hex(bb),hex(want),hex(abi.result))))
   stats[name]['actual_rows_sha'].update(struct.pack('<5Q',aa,bb,want,abi.before,abi.after));stats[name]['base_calls']+=chosen==0x1f80;stats[name]['canary_calls']+=chosen!=0x1f80;effectives[chosen]['calls']+=1
 for name,(fn,ptr,raw) in fns.items():
  require(C.string_at(ptr,len(raw))==raw,'actual consumer text changed');stats[name]['actual_rows_sha']=stats[name]['actual_rows_sha'].hexdigest();consumers[name]['actual_loaded_text_pre_post']=pin(raw)
 for fd in fds:os.close(fd)
 require(sum(v['base_calls'] for v in stats.values())==prior['actual_prior_scalar_calls_total'],'actual full prior scalar rows not consumed')
 objects.update({obj.name:obj.read_bytes(),shared.name:shared.read_bytes(),'packet_emitter.aarch64.o':arm_emitter.object_bytes})
 archive=out/'MACHINE_ARTIFACTS.zip'
 with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as zz:
  for name,b in sorted(objects.items()):
   zi=zipfile.ZipInfo(name,(2026,12,24,0,0,0));zi.external_attr=0o100644<<16;zi.compress_type=zipfile.ZIP_DEFLATED;zz.writestr(zi,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 with zipfile.ZipFile(archive) as zz:require({n:zz.read(n) for n in zz.namelist()}==objects,'actual archive differs')
 _require_source_scope();require(not git(core,'status','--short'),'stock source changed')
 report={'schema':'hepta.audit.binary64-hardware-packet-1549.v1','status':'ACTUAL_STOCK_HIA_PACKET_PRODUCER_AND_X64_HARDWARE_FP_CONSUMER_PASS','scope':'explicit finite raw u64 hardware scalar packet; separate ordinary integer HIA emitter; not typed/default/production/installed','exact_core':CORE,'exact_tree':TREE,'actual_source':pin(src),'actual_verified_core':pin(checked.canonical_bytes),'actual_packet_emitter_vm_calls':vm_calls,'actual_packet_emitter_native_calls':producer_calls,'actual_producer_rows':pin(wire(emitter_rows)),'actual_producer_loaded_text_pre_post':pin(text),'actual_producer_link_binding':ebind,'actual_producer_A64_object_only':pin(arm_emitter.object_bytes),'actual_packets':decoded,'actual_packet_decoder_negative_controls':negatives,'actual_proofs':pin(pr),'actual_proof_count':len(proof['actual_UNSAT_queries']),'ordinary_type_admission':ordinary,'actual_prior_exact_fixture':pin(fixture.read_bytes()),'actual_prior_report':pin(prior_raw),'actual_consumer_x64':consumers,'actual_exact_x64_output_abi_modes':stats,'actual_x64_supported_mxcsr_mask':mask,'actual_x64_modes':effectives,'actual_A64_consumer_object_only':True,'actual_observer_source':pin((HERE/'observer_x64.c').read_bytes()),'actual_archive':pin(archive.read_bytes()),'artifact_members':{k:pin(v) for k,v in objects.items()},'typed_FP_admission':False,'whole_ISA_or_silicon_proof':False,'production_or_owner_authority':False}
 raw=wire(report);require(not any(x in raw for x in (b'/workspace/',b'/home/',b'/tmp/')),'private path in report');(out/'PUBLIC_REPORT.json').write_bytes(raw);print(json.dumps({'report':pin(raw),'x64_stats':stats,'modes':effectives,'proof_count':report['actual_proof_count']},sort_keys=True),flush=True)
if __name__=='__main__':main()
