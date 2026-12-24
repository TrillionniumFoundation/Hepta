#!/usr/bin/env python3
"""Actual QEMU AArch64 conversion execution from exact re-emitted stock object."""
import argparse,hashlib,importlib.util,io,json,os,resource,selectors,shutil,struct,subprocess,sys,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04';PARENT='d4ff5a039b754999ccdc68256955dcddc6804802';QEMU_SHA='73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943'
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def require(ok,why):
 if not ok:raise ValueError(why)
def wire(v):return (json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def git(r,*a):return subprocess.check_output(['git','-C',str(r),*a])
def bind(ELF,objbytes,exebytes):
 obj=ELF(objbytes,1);exe=ELF(exebytes,2);text=obj.data(obj.by['.text']);anchor='u64_to_binary64_bits';symoff=obj.defs[anchor][0];base=exe.defs[anchor][0]-symoff;off=exe.file_at(base,len(text));linked=exe.b[off:off+len(text)];require(all(n in exe.defs and exe.defs[n][0]-base==v and exe.defs[n][1]==s for n,(v,s,_) in obj.defs.items()),'exact original linked function spans differ')
 recon=bytearray(linked);seen=set();records=[]
 for p,info,add in struct.iter_unpack('<QQq',obj.data(obj.by['.rela.text'])):
  require(info&0xffffffff==283 and add==0 and 0<=p<len(text)-3 and p%4==0 and p not in seen and text[p:p+4]==b'\0\0\0\x94','unexpected original CALL26');seen.add(p);require(info>>32<len(obj.syms),'original symbol index')
  n=obj.syms[info>>32][0];word=struct.unpack_from('<I',linked,p)[0];require(word>>26==37,'linked original CALL26 not BL');imm=word&0x3ffffff
  if imm&(1<<25):imm-=1<<26
  target=base+p+imm*4;require(n in exe.defs and target==exe.defs[n][0] and (n in obj.defs or n=='abort'),'actual linked target differs');recon[p:p+4]=text[p:p+4];records.append({'offset':p,'symbol':n,'target':target})
 require(bytes(recon)==text,'linked nonrelocation HIA text differs');phoff=struct.unpack_from('<Q',exe.b,32)[0];ps,pn=struct.unpack_from('<HH',exe.b,54);require(ps==56 and phoff+ps*pn<=len(exe.b),'guest program table');ph=[struct.unpack_from('<II6Q',exe.b,phoff+i*ps) for i in range(pn)];require(not any(t==1 and flags&3==3 for t,flags,*_ in ph) and any(t==0x6474e551 and not flags&1 for t,flags,*_ in ph),'RWX or exec stack')
 return {'object':pin(objbytes),'linked_executable':pin(exebytes),'original_text':pin(text),'linked_text':pin(linked),'linked_text_file_offset':off,'anchor_symbol_offset':symoff,'exact_function_spans':len(obj.defs),'original_CALL26':records,'all_nonrelocation_bytes_exact':True,'no_rwx':True,'nonexec_stack':True}
def main():
 p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path,required=True);p.add_argument('--full-experiment',type=Path,required=True);p.add_argument('--toolcache',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();core=a.hepta.resolve(strict=True);full=a.full_experiment.resolve(strict=True);cache=a.toolcache.resolve(strict=True);out=a.output.absolute();require(out.parent.resolve(strict=True)==out.parent and not out.exists() and not out.is_relative_to(core),'fresh external output');require(shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)),'disk floor3.5GiB');require(git(core,'rev-parse','HEAD').decode().strip()==CORE and git(core,'rev-parse','HEAD^{tree}').decode().strip()==TREE and not git(core,'status','--short'),'exact clean stock source')
 prior_raw=(full/'PUBLIC_REPORT.json').read_bytes();prior=json.loads(prior_raw);source=(HERE/'binary64_integer_q32.hepta').read_bytes();fixture=full/'fixture.bin';require(prior['status']=='ACTUAL_PURE_HIA_INTEGER_Q32_CONVERSION_X64_RUST_ORACLE_PASS' and prior['actual_source']==pin(source) and prior['actual_fixture']==pin(fixture.read_bytes()),'actual x64 report/source/fixture differs')
 # Re-run the actual Rust reference traces from the exact original inputs
 # regenerated from the published independent deterministic corpus.
 sys.path.insert(0,str(HERE));from oracle import datasets,forward,reverse
 fgroups,rgroups=datasets();ref=full/'rust_reference';require(pin(ref.read_bytes())==prior['actual_rust_reference_binary'],'exact independent Rust executable differs')
 for key,groups,func,width in [('forward',fgroups,forward,4),('reverse',rgroups,reverse,6)]:
  vals=[v for _,vs in groups for v in vs];inp=b''.join(struct.pack('<Q',v) for v in vals);expected=b''.join(struct.pack('<'+'Q'*width,*func(v)) for v in vals);r=subprocess.run([str(ref),key],input=inp,capture_output=True,timeout=40);require(r.returncode==0 and r.stdout==expected and prior['actual_rust_reference_traces'][key]=={'input':pin(inp),'actual_output':pin(r.stdout),'rows':len(vals)},'actual independent Rust replay differs '+key)
 old=git(core,'show','102d0f877c972e62794139859ed93f3a3776cb49:experiments/hia-binary64-sqrt-bits-1549-20261224/qualify_a64.py');out.mkdir(mode=0o700);helper=out/'prior_elf_decoder.py';helper.write_bytes(old);sp=importlib.util.spec_from_file_location('prior_elf_decoder',helper);mo=importlib.util.module_from_spec(sp);sp.loader.exec_module(mo);ELF=mo.ELF
 sys.path.insert(0,str(core));from hepta.hia_agent_assembly import assemble_program
 from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
 from tools.check_hia_agent_schema_sources import _require_source_scope
 _require_source_scope();checked=assemble_program(source);require(pin(checked.canonical_bytes)==prior['actual_verified_core'],'actual stock conversion Core differs');im=emit_program_aarch64_direct(checked);require(pin(im.object_bytes)==prior['actual_A64_object_only'],'actual stock A64 object replay differs');ob=out/'binary64_integer_q32.aarch64.o';ob.write_bytes(im.object_bytes)
 archive=(full/'MACHINE_ARTIFACTS.zip').read_bytes();require(pin(archive)==prior['actual_archive'],'prior exact archive differs')
 with zipfile.ZipFile(io.BytesIO(archive)) as z:require(z.read(ob.name)==im.object_bytes and {n:pin(z.read(n)) for n in z.namelist()}==prior['artifact_members'],'prior exact archive member differs')
 root=cache/'root';usr=root/'usr';cross=usr/'aarch64-linux-gnu';lib=cross/'lib';gcc=usr/'bin/aarch64-linux-gnu-gcc-14';ld=usr/'bin/aarch64-linux-gnu-ld.bfd';qemu=usr/'bin/qemu-aarch64';pins={gcc:'fb743ca27a77466c91da66047eec879a615993feaabd860aaf3750e7b222b131',ld:'bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a',lib/'libc.a':'804402064b0766d3e379796ab1539081267fab63673f3585c21427a67867c812',usr/'lib/gcc-cross/aarch64-linux-gnu/14/libgcc.a':'60dbf748e1c310aa50300a33f30bf4ee070061071aee74a52cf115a7b8765e50',qemu:QEMU_SHA};require(all(pin(p.read_bytes())['sha256']==v for p,v in pins.items()),'exact official toolchain pin differs')
 packages=json.loads((cache/'package-identities.json').read_bytes())
 for n,d in packages.items():
  f=cache/'downloads'/Path(d['Filename']).name;require(f.stat().st_size==int(d['Size']) and pin(f.read_bytes())['sha256']==d['SHA256'],'official package payload differs')
 exe=out/'observer';env=dict(os.environ,LD_LIBRARY_PATH=str(usr/'lib/x86_64-linux-gnu'));cmd=[str(gcc),'--sysroot='+str(root),'-B',str(cross/'bin')+'/','-B',str(usr/'lib/gcc-cross/aarch64-linux-gnu/14')+'/','-isystem',str(cross/'include'),'-L',str(lib),'-O2','-static','-Wall','-Wextra','-Werror','-Wl,-z,noexecstack,--no-relax',str(HERE/'observer.c'),str(ob),'-o',str(exe)]
 build=subprocess.run(cmd,env=env,capture_output=True,timeout=40);require(build.returncode==0 and not build.stdout and not build.stderr,'actual A64 static observer link failed '+build.stderr.decode(errors='replace')[-500:]);exe_raw=exe.read_bytes();binding=bind(ELF,ob.read_bytes(),exe_raw)
 negatives=[]
 for label,off in [('wrong_nonrelocation',binding['linked_text_file_offset']),('wrong_CALL26',binding['linked_text_file_offset']+binding['original_CALL26'][0]['offset'])]:
  b=bytearray(exe_raw);b[off]^=1
  try:bind(ELF,ob.read_bytes(),bytes(b))
  except ValueError as e:negatives.append({'case':label,'actual_refusal':str(e),'mutated_guest_executed':False})
  else:raise ValueError('changed linked image admitted')
 caps=[(resource.RLIMIT_CPU,30,'Max cpu time'),(resource.RLIMIT_AS,256<<20,'Max address space'),(resource.RLIMIT_STACK,8<<20,'Max stack size'),(resource.RLIMIT_FSIZE,16<<20,'Max file size'),(resource.RLIMIT_NOFILE,32,'Max open files'),(resource.RLIMIT_CORE,0,'Max core file size')]
 def setup():
  for k,n,_ in caps:resource.setrlimit(k,(n,n))
 def check_host(pid):
  lines=Path(f'/proc/{pid}/limits').read_text().splitlines();res={}
  for _,n,name in caps:
   row=next(x for x in lines if x.startswith(name));tail=row[len(name):].split();require(tail[0]==tail[1]==str(n),'actual host cap differs '+name);res[name]=[int(tail[0]),int(tail[1])]
  return res
 cmd=[str(qemu),'-cpu','max',str(exe),str(fixture),str(binding['linked_text_file_offset']),str(binding['linked_text']['bytes']),str(binding['anchor_symbol_offset'])];env={k:v for k,v in os.environ.items() if not k.startswith(('QEMU_','LD_'))};proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,preexec_fn=setup)
 try:
  sel=selectors.DefaultSelector();sel.register(proc.stdout,selectors.EVENT_READ);require(sel.select(20),'guest readiness timeout');ready=proc.stdout.readline();require(ready==b'READY exact guest caps\n','actual guest caps differ');actual_caps=check_host(proc.pid);stdout,stderr=proc.communicate(b'Y',timeout=60);require(proc.returncode==0 and not stderr,'actual conversion guest failure '+stderr.decode(errors='replace')[-600:])
 finally:
  if proc.poll() is None:proc.kill();proc.wait(timeout=5)
 require(stdout.decode()==prior['actual_x64_native_observer_stdout'],'actual A64 observer row hashes/counts differ prior x64');require(exe.read_bytes()==exe_raw and ob.read_bytes()==im.object_bytes,'actual input image changed');_require_source_scope();require(not git(core,'status','--short'),'stock source changed')
 report={'schema':'hepta.audit.binary64-integer-q32-conversion-a64-1549.v1','status':'ACTUAL_AARCH64_GUEST_COMPLEMENTARY_CONVERSION_PASS','exact_core':CORE,'exact_tree':TREE,'actual_prior_x64_report':pin(prior_raw),'actual_source':pin(source),'actual_verified_core':pin(checked.canonical_bytes),'actual_exact_fixture':pin(fixture.read_bytes()),'actual_exact_rust_reference_replay':prior['actual_rust_reference_traces'],'actual_A64_object_reemit_archive_equal':True,'actual_A64_static_link_binding':binding,'actual_two_link_negative_controls':negatives,'actual_host_guest_caps':actual_caps,'actual_guest_stdout':(ready+stdout).decode(),'actual_guest_exit':proc.returncode,'actual_guest_stderr_bytes':len(stderr),'actual_forward_rows':prior['actual_forward_rows'],'actual_reverse_rows':prior['actual_reverse_rows'],'actual_forward_calls':prior['actual_forward_native_calls'],'actual_reverse_calls':prior['actual_reverse_native_calls'],'actual_total_scalar_calls':prior['actual_total_native_calls'],'actual_prior_forward_and_reverse_packed_rows':{'forward':prior['actual_forward_packed_rows'],'reverse':prior['actual_reverse_packed_rows']},'actual_toolchain_pins':{str(p.relative_to(root)):v for p,v in pins.items()},'actual_existing_official_package_pins':{k:v['SHA256'] for k,v in packages.items()},'actual_QEMU_version':subprocess.check_output([str(qemu),'--version']).decode().splitlines()[0],'physical_device_execution':False,'typed_FP_admission':False,'whole_backend_refinement_proved':False,'production_or_owner_authority':False}
 raw=wire(report);(out/'ACTUAL_A64_GUEST.json').write_bytes(raw);print(json.dumps({'actual_report':pin(raw),'actual_total_scalar_calls':report['actual_total_scalar_calls'],'guest_stdout':report['actual_guest_stdout']},sort_keys=True),flush=True)
if __name__=='__main__':main()
