#!/usr/bin/env python3
"""Exact AArch64 mixed HIA producer/consumer actual local guest qualification."""
import argparse,importlib.util,io,json,os,resource,selectors,shutil,struct,subprocess,sys,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from decode_mixed import pin,require,decode_x64,decode_a64
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04';PARENT='49765da3a3bfec834c7f4b8421827205740768d2';PREFIX='experiments/hia-binary64-hardware-packet-1549-20261224/'
QEMU_SHA='73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943'
def wire(v):return (json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def git(r,*a):return subprocess.check_output(['git','-C',str(r),*a])
def bind_producer(ELF,objbytes,exebytes):
 # Same independent binding algorithm as prior actual guest, with the
 # closed mixed producer's explicitly different anchor export.
 obj=ELF(objbytes,1);exe=ELF(exebytes,2);text=obj.data(obj.by['.text']);anchor='mixed_units';symoff=obj.defs[anchor][0];base=exe.defs[anchor][0]-symoff;off=exe.file_at(base,len(text));linked=exe.b[off:off+len(text)]
 require(all(n in exe.defs and exe.defs[n][0]-base==v and exe.defs[n][1]==size for n,(v,size,_) in obj.defs.items()),'exact producer function spans differ')
 reconstructed=bytearray(linked);seen=set();rels=[]
 for p,info,add in struct.iter_unpack('<QQq',obj.data(obj.by['.rela.text'])):
  require(info&0xffffffff==283 and add==0 and 0<=p<len(text)-3 and p%4==0 and p not in seen and text[p:p+4]==b'\0\0\0\x94','unexpected original CALL26');seen.add(p);require(info>>32<len(obj.syms),'symbol index')
  name=obj.syms[info>>32][0];word=struct.unpack_from('<I',linked,p)[0];require(word>>26==37,'linked original CALL26 not BL');imm=word&0x3ffffff
  if imm&(1<<25):imm-=1<<26
  target=base+p+imm*4;require(name in exe.defs and target==exe.defs[name][0] and (name in obj.defs or name=='abort'),'exact producer linked call differs');reconstructed[p:p+4]=text[p:p+4];rels.append({'offset':p,'symbol':name,'target':target})
 require(bytes(reconstructed)==text,'producer nonrelocation bytes differ')
 phoff=struct.unpack_from('<Q',exe.b,32)[0];ps,pn=struct.unpack_from('<HH',exe.b,54);require(ps==56 and phoff+ps*pn<=len(exe.b),'guest program table');ph=[struct.unpack_from('<II6Q',exe.b,phoff+i*ps) for i in range(pn)];require(not any(t==1 and flags&3==3 for t,flags,*_ in ph) and any(t==0x6474e551 and not flags&1 for t,flags,*_ in ph),'RWX or executable stack')
 return {'object':pin(objbytes),'linked_executable':pin(exebytes),'linked_text':pin(linked),'original_text':pin(text),'linked_text_file_offset':off,'anchor_symbol_offset':symoff,'exact_function_spans':len(obj.defs),'actual_original_CALL26':rels,'all_nonrelocation_bytes_exact':True,'no_rwx':True,'nonexec_stack':True}
def bind_packet(ELF,objbytes,exebytes):
 obj=ELF(objbytes,1);exe=ELF(exebytes,2);export='binary64_mixed_bits';raw=obj.data(obj.by['.text']);require(len(raw)==108 and obj.defs=={export:(0,108,1)} and obj.by['.rela.text'][5]==0,'exact original packet symbol/reloc extent');require(export in exe.defs and exe.defs[export][1]==108,'linked consumer symbol extent');off=exe.file_at(exe.defs[export][0],108);require(exebytes[off:off+108]==raw,'linked consumer text differs');decode_a64(raw)
 return {'object':pin(objbytes),'linked_text':pin(raw),'linked_file_offset':off,'linked_virtual_address':exe.defs[export][0],'no_relocations':True}
def main():
 p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path,required=True);p.add_argument('--full-experiment',type=Path,required=True);p.add_argument('--fixture',type=Path,required=True);p.add_argument('--toolcache',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 core=a.hepta.resolve(strict=True);full=a.full_experiment.resolve(strict=True);fixture=a.fixture.resolve(strict=True);cache=a.toolcache.resolve(strict=True);out=a.output.absolute();require(out.parent.resolve(strict=True)==out.parent and not out.exists() and not out.is_relative_to(core),'fresh external output');require(git(core,'rev-parse','HEAD').decode().strip()==CORE and git(core,'rev-parse','HEAD^{tree}').decode().strip()==TREE and not git(core,'status','--short'),'exact clean stock source');require(shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)),'disk floor3.5GiB')
 prior_raw=(full/'ACTUAL_MIXED_REPORT.json').read_bytes();prior=json.loads(prior_raw);src=(HERE/'mixed_emit.hepta').read_bytes();require(prior['actual_source']==pin(src) and prior['actual_fixture']==pin(fixture.read_bytes()) and prior['status']=='ACTUAL_MIXED_HARDWARE_PACKET_SOURCE_X64_ABI_AND_BALANCED_BENCHMARK_PASS','exact actual x64 mixed report/fixture/source differs')
 abi=(HERE/'observer_a64_abi_original.S').read_bytes();require(abi==git(core,'show',PARENT+':'+PREFIX+'observer_a64_abi.S'),'exact previous ABI observer source differs')
 # Only append raw X2 argument capture and return capture plus GNU .endm.
 require(abi.count(b'.endmacro\n')==1 and abi.count(b'    ldp x0, x1, [x9, #8]\n')==1 and abi.count(b'    str x1, [x9, #48]\n')==1,'exact original adapter insertion sites')
 adapted=abi.replace(b'.endmacro\n',b'.endm\n',1).replace(b'    ldp x0, x1, [x9, #8]\n',b'    ldp x0, x1, [x9, #8]\n    ldr x2, [x9, #176]\n',1).replace(b'    str x1, [x9, #48]\n',b'    str x1, [x9, #48]\n    str x2, [x9, #184]\n',1)
 require(adapted.replace(b'.endm\n',b'.endmacro\n',1).replace(b'    ldr x2, [x9, #176]\n',b'',1).replace(b'    str x2, [x9, #184]\n',b'',1)==abi,'adaptation inverse differs')
 old=git(core,'show','102d0f877c972e62794139859ed93f3a3776cb49:experiments/hia-binary64-sqrt-bits-1549-20261224/qualify_a64.py');out.mkdir(mode=0o700);helper=out/'prior_elf_decoder.py';helper.write_bytes(old);sp=importlib.util.spec_from_file_location('old_elf',helper);mo=importlib.util.module_from_spec(sp);sp.loader.exec_module(mo);ELF=mo.ELF;abi_path=out/'observer_a64_abi_triple_gnu.S';abi_path.write_bytes(adapted)
 sys.path.insert(0,str(core));from hepta.hia_agent_assembly import assemble_program
 from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
 from tools.check_hia_agent_schema_sources import _require_source_scope
 _require_source_scope();checked=assemble_program(src);require(pin(checked.canonical_bytes)==prior['actual_verified_core'],'exact producer verified Core');arm=emit_program_aarch64_direct(checked);require(pin(arm.object_bytes)==prior['actual_producer_A64_object_only'],'stock producer re-emission differs')
 archive=(full/'MACHINE_ARTIFACTS.zip').read_bytes();require(pin(archive)==prior['actual_archive'],'machine archive differs');producer=out/'mixed_emitter.aarch64.o';producer.write_bytes(arm.object_bytes);packet=out/'mixed_packet.aarch64.o'
 with zipfile.ZipFile(io.BytesIO(archive)) as z:
  require(z.read(producer.name)==arm.object_bytes and {n:pin(z.read(n)) for n in z.namelist()}==prior['artifact_members'],'exact archive differs');packet.write_bytes(z.read(packet.name))
 raw=ELF(packet.read_bytes(),1).data(ELF(packet.read_bytes(),1).by['.text']);require(decode_a64(raw)==prior['actual_decoded_packets']['aarch64'],'exact A64 packet decode');xraw=b''.join(bytes.fromhex(v['bytes']) for v in prior['actual_decoded_packets']['x86_64']['instructions']);require(decode_x64(xraw)==prior['actual_decoded_packets']['x86_64'],'exact x64 packet receipt');packet_fixture=out/'packets.bin';packet_fixture.write_bytes(b'HIA64MHW'+xraw+raw)
 root=cache/'root';usr=root/'usr';cross=usr/'aarch64-linux-gnu';lib=cross/'lib';gcc=usr/'bin/aarch64-linux-gnu-gcc-14';ld=usr/'bin/aarch64-linux-gnu-ld.bfd';qemu=usr/'bin/qemu-aarch64';pins={gcc:'fb743ca27a77466c91da66047eec879a615993feaabd860aaf3750e7b222b131',ld:'bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a',lib/'libc.a':'804402064b0766d3e379796ab1539081267fab63673f3585c21427a67867c812',usr/'lib/gcc-cross/aarch64-linux-gnu/14/libgcc.a':'60dbf748e1c310aa50300a33f30bf4ee070061071aee74a52cf115a7b8765e50',qemu:QEMU_SHA};require(all(pin(p.read_bytes())['sha256']==v for p,v in pins.items()),'official toolchain pin differs')
 packages=json.loads((cache/'package-identities.json').read_bytes())
 for n,d in packages.items():
  f=cache/'downloads'/Path(d['Filename']).name;require(f.stat().st_size==int(d['Size']) and pin(f.read_bytes())['sha256']==d['SHA256'],'official package pin differs '+n)
 exe=out/'observer';env=dict(os.environ,LD_LIBRARY_PATH=str(usr/'lib/x86_64-linux-gnu'));cmd=[str(gcc),'--sysroot='+str(root),'-B',str(cross/'bin')+'/','-B',str(usr/'lib/gcc-cross/aarch64-linux-gnu/14')+'/','-isystem',str(cross/'include'),'-L',str(lib),'-O2','-static','-Wall','-Wextra','-Werror','-Wl,-z,noexecstack,--no-relax',str(HERE/'observer_a64.c'),str(abi_path),str(producer),str(packet),'-o',str(exe)]
 build=subprocess.run(cmd,env=env,capture_output=True,timeout=40);require(build.returncode==0 and not build.stdout and not build.stderr,'actual A64 static observer link failed '+build.stderr.decode(errors='replace')[-500:])
 exe_raw=exe.read_bytes();pb=bind_producer(ELF,producer.read_bytes(),exe_raw);cb=bind_packet(ELF,packet.read_bytes(),exe_raw);neg=[]
 for label,ptr in [('wrong_producer_nonreloc',pb['linked_text_file_offset']),('wrong_producer_CALL26',pb['linked_text_file_offset']+pb['actual_original_CALL26'][0]['offset']),('wrong_consumer_text',cb['linked_file_offset'])]:
  b=bytearray(exe_raw);b[ptr]^=1
  try:
   if label=='wrong_consumer_text':bind_packet(ELF,packet.read_bytes(),bytes(b))
   else:bind_producer(ELF,producer.read_bytes(),bytes(b))
  except ValueError as e:neg.append({'case':label,'actual_refusal':str(e),'mutant_executed':False})
  else:raise ValueError('altered link accepted')
 caps=[(resource.RLIMIT_CPU,30,'Max cpu time'),(resource.RLIMIT_AS,256<<20,'Max address space'),(resource.RLIMIT_STACK,8<<20,'Max stack size'),(resource.RLIMIT_FSIZE,16<<20,'Max file size'),(resource.RLIMIT_NOFILE,32,'Max open files'),(resource.RLIMIT_CORE,0,'Max core file size')]
 def setup():
  for k,n,_ in caps:resource.setrlimit(k,(n,n))
 def check_host(pid):
  lines=Path(f'/proc/{pid}/limits').read_text().splitlines();res={}
  for _,n,name in caps:
   row=next(x for x in lines if x.startswith(name));tail=row[len(name):].split();require(tail[0]==tail[1]==str(n),'actual host cap differs '+name);res[name]=[int(tail[0]),int(tail[1])]
  return res
 cmd=[str(qemu),'-cpu','max',str(exe),str(fixture),str(packet_fixture),str(pb['linked_text_file_offset']),str(pb['linked_text']['bytes']),str(pb['anchor_symbol_offset'])];env={k:v for k,v in os.environ.items() if not k.startswith(('QEMU_','LD_'))};proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,preexec_fn=setup)
 try:
  sel=selectors.DefaultSelector();sel.register(proc.stdout,selectors.EVENT_READ);require(sel.select(20),'guest readiness timeout');ready=proc.stdout.readline();require(ready==b'READY exact guest caps\n','actual guest caps differ');actual_caps=check_host(proc.pid);stdout,stderr=proc.communicate(b'Y',timeout=60);require(proc.returncode==0 and not stderr,'actual A64 guest failure '+stderr.decode(errors='replace')[-600:])
 finally:
  if proc.poll() is None:proc.kill();proc.wait(timeout=5)
 lines=stdout.decode().splitlines();require(lines[-1]=='PASS producer 163 all_loaded_text_pre_post ABI_X0_X1_X2_X30_SP_X18_X19_X29_D8_D15_FPCR_FPSR','guest terminal differs')
 modes=[]
 for line in lines[:-2]:
  _,i,rc,rs,oc,osr,n=line.split();modes.append({'index':int(i),'requested_FPCR':rc,'requested_FPSR':rs,'actual_FPCR':oc,'actual_FPSR':osr,'calls':int(n)})
 _,name,base,extra,digest=lines[-2].split();stats=prior['actual_x64_scoped_result_ABI']['PacketHIA'];require(name=='mixed' and int(base)==stats['base']==88061 and int(extra)*9==stats['canary']*7 and len(modes)==8 and sum(v['calls'] for v in modes)==int(base)+int(extra),'actual guest row/canary count differs')
 require(exe.read_bytes()==exe_raw and producer.read_bytes()==arm.object_bytes and pin(packet.read_bytes())==prior['actual_A64_packet_object_only'],'guest actual images changed');_require_source_scope();require(not git(core,'status','--short'),'stock source changed')
 report={'schema':'hepta.audit.binary64-mixed-hardware-packet-a64-1549.v1','status':'ACTUAL_AARCH64_GUEST_MIXED_HIA_PACKET_AND_TRIPLE_ABI_PASS','exact_core':CORE,'exact_tree':TREE,'actual_prior_x64_mixed_report':pin(prior_raw),'actual_source':pin(src),'actual_verified_core':pin(checked.canonical_bytes),'actual_exact_fixture':pin(fixture.read_bytes()),'actual_packet_fixture':pin(packet_fixture.read_bytes()),'actual_prior_abi_observer':pin(abi),'actual_adapted_triple_gnu_abi_observer':pin(adapted),'exact_observer_only_changes':['one .endmacro -> .endm','load X2 from appended context offset176 before BLR','store immediate X2 to appended context offset184 after BLR'],'actual_producer_static_link_binding':pb,'actual_consumer_static_link_binding':cb,'actual_link_negative_controls':neg,'actual_guest_caps':actual_caps,'actual_guest_stdout':(ready+stdout).decode(),'actual_guest_exit':proc.returncode,'actual_guest_stderr_bytes':len(stderr),'actual_guest_producer_native_calls':163,'actual_guest_mixed_base_calls':int(base),'actual_guest_mixed_canary_calls':int(extra),'actual_guest_mixed_total':int(base)+int(extra),'actual_guest_FNV_digest':digest,'actual_guest_modes':modes,'actual_toolchain_pins':{str(p.relative_to(root)):v for p,v in pins.items()},'actual_existing_official_package_pins':{k:v['SHA256'] for k,v in packages.items()},'actual_QEMU_version':subprocess.check_output([str(qemu),'--version']).decode().splitlines()[0],'physical_device_execution':False,'typed_FP_admission':False,'whole_ISA_or_silicon_proof':False,'production_or_owner_authority':False}
 b=wire(report);(out/'ACTUAL_A64_GUEST.json').write_bytes(b);print(json.dumps({'report':pin(b),'actual_guest_producer':163,'actual_guest_consumer':report['actual_guest_mixed_total'],'modes':modes},sort_keys=True),flush=True)
if __name__=='__main__':main()
