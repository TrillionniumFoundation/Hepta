#!/usr/bin/env python3
"""Actual AArch64 guest producer + five hardware packet consumers, immutable prior fixture."""
import argparse,hashlib,importlib.util,io,json,os,resource,selectors,shutil,struct,subprocess,sys,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from decode import NAMES,pin,require,decode_x64,decode_a64
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04';PRIOR='d5bb880f08a168c916cda32fc13ca75b53c87d59'
QEMU_SHA='73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943'
def wire(v):return (json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def git(r,*a):return subprocess.check_output(['git','-C',str(r),*a])
def bind_producer(ELF,objbytes,exebytes):
 obj=ELF(objbytes,1);exe=ELF(exebytes,2);text=obj.data(obj.by['.text']);anchor='packet_units';symoff=obj.defs[anchor][0];base=exe.defs[anchor][0]-symoff;file_off=exe.file_at(base,len(text));linked=exe.b[file_off:file_off+len(text)]
 require(all(n in exe.defs and exe.defs[n][0]-base==val and exe.defs[n][1]==size for n,(val,size,_) in obj.defs.items()),'actual producer function spans differ')
 reconstructed=bytearray(linked);rels=list(struct.iter_unpack('<QQq',obj.data(obj.by['.rela.text'])));seen=set();records=[]
 for off,info,add in rels:
  require(info&0xffffffff==283 and add==0 and 0<=off<len(text)-3 and off%4==0 and off not in seen and text[off:off+4]==b'\0\0\0\x94','unexpected producer CALL26');seen.add(off);require(info>>32<len(obj.syms),'producer symbol index')
  name=obj.syms[info>>32][0];word=struct.unpack_from('<I',linked,off)[0];require(word>>26==37,'linked producer CALL26 not BL');imm=word&0x3ffffff
  if imm&(1<<25):imm-=1<<26
  target=base+off+imm*4;require(name in exe.defs and target==exe.defs[name][0] and (name in obj.defs or name=='abort'),'producer actual CALL target differs');reconstructed[off:off+4]=text[off:off+4];records.append({'offset':off,'symbol':name,'target':target})
 require(bytes(reconstructed)==text,'producer linked nonrelocation bytes differ')
 phoff=struct.unpack_from('<Q',exe.b,32)[0];ps,pn=struct.unpack_from('<HH',exe.b,54);require(ps==56 and phoff+ps*pn<=len(exe.b),'guest program table extent');ph=[struct.unpack_from('<II6Q',exe.b,phoff+i*ps) for i in range(pn)];require(not any(t==1 and flags&3==3 for t,flags,*_ in ph) and any(t==0x6474e551 and not flags&1 for t,flags,*_ in ph),'RWX segment or exec stack')
 return {'object':pin(objbytes),'linked_executable':pin(exebytes),'linked_text':pin(linked),'original_text':pin(text),'linked_text_file_offset':file_off,'anchor_symbol_offset':symoff,'exact_function_spans':len(obj.defs),'actual_original_CALL26':records,'all_nonrelocation_bytes_exact':True,'no_rwx':True,'nonexec_stack':True}
def bind_packet(ELF,objbytes,exebytes,name):
 obj=ELF(objbytes,1);exe=ELF(exebytes,2);export='fp_'+name+'_bits';raw=obj.data(obj.by['.text']);require(len(raw)==68 and obj.defs=={export:(0,68,1)} and obj.by['.rela.text'][5]==0,'exact zero-relocation consumer inventory differs')
 require(export in exe.defs and exe.defs[export][1]==68,'linked consumer symbol extent differs');off=exe.file_at(exe.defs[export][0],68);require(exebytes[off:off+68]==raw,'linked consumer bytes differ');decode_a64(raw,name);return {'object':pin(objbytes),'linked_text':pin(raw),'linked_file_offset':off,'linked_virtual_address':exe.defs[export][0],'no_relocations':True}
def main():
 p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path,required=True);p.add_argument('--full-experiment',type=Path,required=True);p.add_argument('--fixture',type=Path,required=True);p.add_argument('--toolcache',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 core=a.hepta.resolve(strict=True);full=a.full_experiment.resolve(strict=True);fixture=a.fixture.resolve(strict=True);cache=a.toolcache.resolve(strict=True);out=a.output.absolute();require(out.parent.resolve(strict=True)==out.parent and not out.exists() and not out.is_relative_to(core),'fresh output');require(git(core,'rev-parse','HEAD').decode().strip()==CORE and git(core,'rev-parse','HEAD^{tree}').decode().strip()==TREE and not git(core,'status','--short'),'exact clean source')
 require(shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)),'disk floor3.5GiB')
 prior_report=(full/'PUBLIC_REPORT.json').read_bytes();prior=json.loads(prior_report);source=(HERE/'packet_emit.hepta').read_bytes();require(prior['actual_source']==pin(source) and prior['status']=='ACTUAL_STOCK_HIA_PACKET_PRODUCER_AND_X64_HARDWARE_FP_CONSUMER_PASS' and prior['actual_prior_exact_fixture']==pin(fixture.read_bytes()),'exact actual x64 packet report/source/fixture differs')
 previous=git(core,'show',PRIOR+':experiments/hia-binary64-coalesced-1549-20261224/ACTUAL_COALESCED_BENCHMARK.json');require(pin(previous)==prior['actual_prior_report'],'exact prior full scalar fixture provenance differs')
 abi=(HERE/'observer_a64_abi.S').read_bytes();require(abi==git(core,'show',CORE+':experiments/hia_arm64_binary64_leaf_20261224/android_fp_observer.S'),'exact original ABI observer changed')
 # Exact independent AArch64 ELF class from prior successful sqrt guest.
 old=git(core,'show','102d0f877c972e62794139859ed93f3a3776cb49:experiments/hia-binary64-sqrt-bits-1549-20261224/qualify_a64.py')
 out.mkdir(mode=0o700);require(abi.count(b'.endmacro\n')==1,'original ABI observer macro terminator differs');gnu_abi=out/'observer_a64_abi_gnu.S';gnu_abi.write_bytes(abi.replace(b'.endmacro\n',b'.endm\n',1));helper=out/'prior_elf_decoder.py';helper.write_bytes(old);sp=importlib.util.spec_from_file_location('prior_elf_decoder',helper);mo=importlib.util.module_from_spec(sp);sp.loader.exec_module(mo);ELF=mo.ELF
 sys.path.insert(0,str(core));from hepta.hia_agent_assembly import assemble_program
 from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
 from tools.check_hia_agent_schema_sources import _require_source_scope
 _require_source_scope();checked=assemble_program(source);require(pin(checked.canonical_bytes)==prior['actual_verified_core'],'exact producer verified Core differs');arm=emit_program_aarch64_direct(checked);require(pin(arm.object_bytes)==prior['actual_producer_A64_object_only'],'stock producer exact re-emission differs')
 arch=(full/'MACHINE_ARTIFACTS.zip').read_bytes();require(pin(arch)==prior['actual_archive'],'prior machine archive differs')
 packets={};paths=[];producer=out/'packet_emitter.aarch64.o';producer.write_bytes(arm.object_bytes)
 with zipfile.ZipFile(io.BytesIO(arch)) as zz:
  require(zz.read(producer.name)==arm.object_bytes and {n:pin(zz.read(n)) for n in zz.namelist()}==prior['artifact_members'],'archive members differ')
  guest_fixture=out/'packets.bin'
  with guest_fixture.open('xb') as f:
   f.write(b'HIA64PKT')
   for target,dec in [('x86_64',decode_x64),('aarch64',decode_a64)]:
    for name in NAMES:
     n='fp_'+name+'_bits.'+target+'.o';ob=zz.read(n)
     if target=='aarch64':raw=ELF(ob,1).data(ELF(ob,1).by['.text']);path=out/n;path.write_bytes(ob);paths.append(path);packets[name]=ob
     else:
      # x64 physical text is decoded from the exact prior packet receipt.
      # Reconstruct only data bytes from its independent decoder records;
      # the entire x64 object was already bound and executed in prior report.
      raw=b''.join(bytes.fromhex(x['bytes']) for x in prior['actual_packets'][target][name]['operations'])
     require(dec(raw,name)==prior['actual_packets'][target][name],'exact decoded packet receipt differs')
     f.write(raw)
 root=cache/'root';usr=root/'usr';cross=usr/'aarch64-linux-gnu';lib=cross/'lib';gcc=usr/'bin/aarch64-linux-gnu-gcc-14';ld=usr/'bin/aarch64-linux-gnu-ld.bfd';qemu=usr/'bin/qemu-aarch64';pins={gcc:'fb743ca27a77466c91da66047eec879a615993feaabd860aaf3750e7b222b131',ld:'bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a',lib/'libc.a':'804402064b0766d3e379796ab1539081267fab63673f3585c21427a67867c812',usr/'lib/gcc-cross/aarch64-linux-gnu/14/libgcc.a':'60dbf748e1c310aa50300a33f30bf4ee070061071aee74a52cf115a7b8765e50',qemu:QEMU_SHA};require(all(pin(p.read_bytes())['sha256']==v for p,v in pins.items()),'official toolchain pins differ')
 packages=json.loads((cache/'package-identities.json').read_bytes())
 for n,d in packages.items():
  f=cache/'downloads'/Path(d['Filename']).name;require(f.stat().st_size==int(d['Size']) and pin(f.read_bytes())['sha256']==d['SHA256'],'official package pin differs '+n)
 exe=out/'observer';env=dict(os.environ,LD_LIBRARY_PATH=str(usr/'lib/x86_64-linux-gnu'));cmd=[str(gcc),'--sysroot='+str(root),'-B',str(cross/'bin')+'/','-B',str(usr/'lib/gcc-cross/aarch64-linux-gnu/14')+'/','-isystem',str(cross/'include'),'-L',str(lib),'-O2','-static','-Wall','-Wextra','-Werror','-Wl,-z,noexecstack,--no-relax',str(HERE/'observer_a64.c'),str(gnu_abi),str(producer),*map(str,paths),'-o',str(exe)]
 build=subprocess.run(cmd,env=env,capture_output=True,timeout=40);require(build.returncode==0 and not build.stdout and not build.stderr,'actual A64 static observer compile/link failed '+build.stderr.decode(errors='replace')[-500:])
 exe_raw=exe.read_bytes();binding=bind_producer(ELF,producer.read_bytes(),exe_raw);consumer={n:bind_packet(ELF,ob,exe_raw,n) for n,ob in packets.items()}
 negatives=[]
 for label,offset in [('producer_wrong_nonrelocation',binding['linked_text_file_offset']),('producer_wrong_CALL26',binding['linked_text_file_offset']+binding['actual_original_CALL26'][0]['offset'])]:
  b=bytearray(exe_raw);b[offset]^=1
  try:bind_producer(ELF,producer.read_bytes(),bytes(b))
  except ValueError as e:negatives.append({'case':label,'actual_refusal':str(e),'mutant_executed':False})
  else:raise ValueError('mutated producer link accepted')
 for name in NAMES:
  b=bytearray(exe_raw);b[consumer[name]['linked_file_offset']]^=1
  try:bind_packet(ELF,packets[name],bytes(b),name)
  except ValueError as ex:negatives.append({'case':'wrong_consumer_'+name,'actual_refusal':str(ex),'mutant_executed':False})
  else:raise ValueError('mutated consumer link accepted')
 caps=[(resource.RLIMIT_CPU,30,'Max cpu time'),(resource.RLIMIT_AS,256<<20,'Max address space'),(resource.RLIMIT_STACK,8<<20,'Max stack size'),(resource.RLIMIT_FSIZE,16<<20,'Max file size'),(resource.RLIMIT_NOFILE,32,'Max open files'),(resource.RLIMIT_CORE,0,'Max core file size')]
 def setup():
  for k,n,_ in caps:resource.setrlimit(k,(n,n))
 def check_host(pid):
  lines=Path(f'/proc/{pid}/limits').read_text().splitlines();res={}
  for _,n,name in caps:
   row=next(x for x in lines if x.startswith(name));tail=row[len(name):].split();require(tail[0]==tail[1]==str(n),'actual host cap mismatch '+name);res[name]=[int(tail[0]),int(tail[1])]
  return res
 run=[str(qemu),'-cpu','max',str(exe),str(fixture),str(guest_fixture),str(binding['linked_text_file_offset']),str(binding['linked_text']['bytes']),str(binding['anchor_symbol_offset'])];env={k:v for k,v in os.environ.items() if not k.startswith(('QEMU_','LD_'))};proc=subprocess.Popen(run,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,preexec_fn=setup)
 try:
  sel=selectors.DefaultSelector();sel.register(proc.stdout,selectors.EVENT_READ);require(sel.select(20),'readiness timeout');ready=proc.stdout.readline();require(ready==b'READY exact guest caps\n','actual guest limits differ');actual_caps=check_host(proc.pid);stdout,stderr=proc.communicate(b'Y',timeout=60);require(proc.returncode==0 and not stderr,'actual guest failed '+stderr.decode(errors='replace')[-500:])
 finally:
  if proc.poll() is None:proc.kill();proc.wait(timeout=5)
 lines=stdout.decode().splitlines();require(lines[-1]=='PASS producer 547 all_loaded_text_pre_post ABI_X30_SP_X18_X19_X29_D8_D15_FPCR_FPSR','actual guest terminal differs')
 modes=[];stats={}
 for line in lines[:-1]:
  v=line.split()
  if v[0]=='MODE':
   _,idx,cr,sr,actual_cr,actual_sr,n=v;modes.append({'index':int(idx),'requested_FPCR':cr,'requested_FPSR':sr,'actual_FPCR':actual_cr,'actual_FPSR':actual_sr,'calls':int(n)})
  elif v[0]=='PASS':
   _,name,base,extra,digest=v;stats[name]={'base_calls':int(base),'canary_calls':int(extra),'actual_FNV_row_digest':digest}
  else:raise ValueError('unexpected actual A64 result line')
 require(len(modes)==8 and set(stats)==set(NAMES) and sum(v['base_calls'] for v in stats.values())==1447002 and sum(v['calls'] for v in modes)==sum(v['base_calls']+v['canary_calls'] for v in stats.values()),'guest row counts differ')
 for name in NAMES:require(stats[name]['base_calls']==prior['actual_exact_x64_output_abi_modes'][name]['base_calls'] and stats[name]['canary_calls']*9==prior['actual_exact_x64_output_abi_modes'][name]['canary_calls']*7,'exact guest canary selection differs')
 require(exe.read_bytes()==exe_raw and producer.read_bytes()==arm.object_bytes and all(p.read_bytes()==packets[p.name[3:-len('_bits.aarch64.o')]] for p in paths),'guest input image changed')
 _require_source_scope();require(not git(core,'status','--short'),'stock source changed')
 report={'schema':'hepta.audit.binary64-hardware-packet-a64-1549.v1','status':'ACTUAL_AARCH64_GUEST_HIA_PACKET_PRODUCER_AND_HARDWARE_FP_CONSUMER_PASS','exact_core':CORE,'exact_tree':TREE,'actual_prior_x64_packet_report':pin(prior_report),'actual_source':pin(source),'actual_verified_core':pin(checked.canonical_bytes),'exact_stock_emitter_a64_reemit_archive_equal':True,'actual_original_abi_observer_source':pin(abi),'actual_GNU_as_observer_source':pin(gnu_abi.read_bytes()),'only_observer_macro_dialect_translation':'.endmacro -> .endm exactly once; initial GNU as original rejected unexpected end of file in marker macro; no HIA packet/source translation','actual_guest_observer_source':pin((HERE/'observer_a64.c').read_bytes()),'actual_prior_exact_fixture':pin(fixture.read_bytes()),'actual_packet_fixture':pin(guest_fixture.read_bytes()),'actual_producer_static_link_binding':binding,'actual_consumer_static_link_bindings':consumer,'actual_link_negative_controls':negatives,'actual_host_guest_caps':actual_caps,'actual_guest_stdout':(ready+stdout).decode(),'actual_guest_exit':proc.returncode,'actual_guest_stderr_bytes':len(stderr),'actual_producer_native_calls':547,'actual_guest_all_consumer_calls':sum(v['calls'] for v in modes),'actual_guest_results_and_ABI':stats,'actual_guest_fpcr_fpsr_modes':modes,'actual_QEMU_version':subprocess.check_output([str(qemu),'--version']).decode().splitlines()[0],'actual_toolchain_pins':{str(p.relative_to(root)):v for p,v in pins.items()},'actual_existing_verified_official_package_pins':{k:v['SHA256'] for k,v in packages.items()},'physical_device_execution':False,'typed_FP_admission':False,'whole_ISA_or_silicon_proof':False,'production_or_owner_authority':False}
 raw=wire(report);require(not any(x in raw for x in (b'/workspace/',b'/home/',b'/tmp/')),'private path in report');(out/'ACTUAL_A64_GUEST.json').write_bytes(raw);print(json.dumps({'report':pin(raw),'actual_guest_calls':report['actual_guest_all_consumer_calls'],'stats':stats,'modes':modes},sort_keys=True),flush=True)
if __name__=='__main__':main()
