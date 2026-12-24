#!/usr/bin/env python3
import argparse,ast,ctypes as C,fcntl,gzip,hashlib,importlib.util,json,os,resource,selectors,struct,subprocess,sys,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from compose import compose,prior_bodies,pin,require
from decode import decode,controls
from generate_source import generate
from fixture import build
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04'
PACKET_PRIOR='49765da3a3bfec834c7f4b8421827205740768d2';PACKET_PREFIX='experiments/hia-binary64-hardware-packet-1549-20261224/'
COALESCED='d5bb880f08a168c916cda32fc13ca75b53c87d59';COALP='experiments/hia-binary64-coalesced-1549-20261224/'
def wire(v):return (json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def git(r,*a):return subprocess.check_output(['git','-C',str(r),*a])
def run(a,**kw):
 r=subprocess.run(list(map(str,a)),capture_output=True,timeout=90,**kw);require(r.returncode==0,'command failed '+r.stderr.decode(errors='replace')[-1200:]);return r.stdout
def load_source(core,ref,path,dest,name):
 raw=git(core,'show',ref+':'+path);dest.write_bytes(raw);sp=importlib.util.spec_from_file_location(name,dest);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
def seal(raw):
 fd=os.memfd_create('hia-finite-mixed',os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING);require(os.write(fd,raw)==len(raw),'write');fcntl.fcntl(fd,1033,15);require(fcntl.fcntl(fd,1034)&15==15 and os.pread(fd,len(raw),0)==raw,'sealed identity');return fd
def main():
 p=argparse.ArgumentParser()
 for n in ['hepta','prior','order-prior','toolcache','z3-package','output']:p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();core=a.hepta.resolve();out=a.output.absolute();cache=a.toolcache.resolve();require(not out.exists() and not out.is_relative_to(core),'fresh external output');require(git(core,'rev-parse','HEAD').decode().strip()==CORE and git(core,'rev-parse','HEAD^{tree}').decode().strip()==TREE and not git(core,'status','--short'),'exact stock source');out.mkdir(mode=0o700)
 fixture=out/'tuple.bin';dataset=build(core,a.prior.resolve(),a.order_prior.resolve(),fixture)
 sys.path[:0]=[str(core),str(a.z3_package.resolve())]
 import z3 as z
 from hepta.hia_agent_assembly import assemble_program
 from hepta.hia_program_runtime import execute_program
 from hepta.hia_program_native import emit_program_machine,compile_program_machine
 from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
 from hepta.hia_machine_elf import write_elf_object as xelf
 from hepta.hia_machine_aarch64_elf import write_elf_object as aelf
 from hepta.hia_safe_core_leaf_elf import bind_scalar_leaf_artifact
 from tools.check_hia_agent_schema_sources import _require_source_scope
 _require_source_scope();src=(HERE/'packet_emit.hepta').read_bytes();require(src==generate(core).encode(),'exact deterministic HIA source');checked=assemble_program(src);require(set(checked.as_dict()['exports'])=={'packet_units','packet_unit'},'producer exact exports')
 # Exact code field packing; composition is conditional on already proven
 # selected body semantics and masked private FP control. Sticky status flags
 # are never read by selected inner instructions to determine result.
 require(z.get_version_string()=='4.15.4','Z3 pin');s0,s1,c,o=z.BitVecs('s0 s1 class order',64);packed=s0|(s1<<2)|(c<<4)|(o<<7);domain=z.And(z.ULE(s0,3),z.ULE(s1,3),z.ULE(c,4),z.ULE(o,3));proof=[]
 for name,expr in [('lossless_status0',packed&3==s0),('lossless_status1',z.LShR(packed,2)&3==s1),('lossless_class',z.LShR(packed,4)&7==c),('lossless_order',z.LShR(packed,7)&3==o),('packed_extent',z.ULT(packed,512))]:
  sol=z.Solver();sol.add(domain,z.Not(expr));require(sol.check()==z.unsat,'packing proof '+name);proof.append({'name':name,'actual':'unsat','query':pin(sol.to_smt2().encode())})
 expected,composition=compose(core);bodies,_=prior_bodies(core)
 im=emit_program_machine(checked);obj=out/'producer.x86_64.o';so=out/'producer.x86_64.so';log=[];rr=compile_program_machine(im,program=checked,output=obj,kind='object',linker='/missing/no-linker',command_log=log,timeout_seconds=20);require(not log and obj.read_bytes()==im.object_bytes and rr['claims']['direct_machine_code'] and not rr['claims']['assembler_used'],'direct producer');compile_program_machine(im,program=checked,output=so,kind='shared',linker='ld',command_log=[],timeout_seconds=20)
 eb=load_source(core,COALESCED,COALP+'elf_binding.py',out/'prior_elf_binding.py','prior_elf_binding');eb.EXPORTS=('packet_units','packet_unit');binding=eb.bind_linked_text(obj.read_bytes(),so.read_bytes());er,en,ed,est=eb.elf(so.read_bytes(),62,3);tx=ed(en.index('.text'));anchor=next(v for v in eb.symbol_table(er,en,ed,est,'.dynsym') if v['name']=='packet_units');lib=C.CDLL(str(so));s=lib.packet_units;s.argtypes=[C.c_uint64]*2;s.restype=C.c_uint64;u=lib.packet_unit;u.argtypes=[C.c_uint64]*3;u.restype=C.c_uint64;addr=C.cast(s,C.c_void_p).value-(anchor['value']-er[en.index('.text')][3]);require(C.string_at(addr,len(tx))==tx,'producer loaded text')
 calls=0;rows=[];packets=[];dec=[];negative=[]
 def both(name,args,fn):
  nonlocal calls
  v=fn(*args);r=execute_program(checked,name,args);require(r['status']=='returned' and r['result']==v,'actual stock VM/native producer differs');calls+=1;rows.append((name,args,v));return v
 pf=out/'packets.bin'
 with pf.open('xb') as f:
  f.write(b'HIAMIXB1')
  for t in range(2):
   n=both('packet_units',[t,0],s);require(n>0 and n<2048,'size scope');units=[both('packet_unit',[t,0,i],u) for i in range(n)];raw=bytes(units) if t==0 else struct.pack('<'+'I'*n,*units);require(raw==expected[t],'exact selected composition');packets.append(raw);dec.append(decode(raw,t,bodies[t]));negative+=controls(raw,t,bodies[t]);f.write(struct.pack('<Q',n)+raw)
   for k in [n,n+1,(1<<64)-1]:require(both('packet_unit',[t,0,k],u)==(1<<64)-1,'index refused')
 for t,o in [(2,0),((1<<64)-1,0),(0,1),(1,1),(0,(1<<64)-1),((1<<64)-1,(1<<64)-1)]:require(both('packet_units',[t,o],s)==0 and both('packet_unit',[t,o,0],u)==(1<<64)-1,'selector refused')
 require(C.string_at(addr,len(tx))==tx,'producer text changed');print('producer PASS',calls,'decoder negatives',len(negative),flush=True)
 arm=emit_program_aarch64_direct(checked);ao=out/'producer.aarch64.o';ao.write_bytes(arm.object_bytes)
 typed={}
 for typ in ('u64','f32','f64','vec4f32'):
  try:v=assemble_program(f'hia-asm.v2 hepta.hia.program.v9 fp_probe\nexports(entry)\nfn entry(x:{typ}) -> ({typ}) effects() entry(start)\nblock start(*)\n  ret(x)\nend\n')
  except ValueError as e:require(typ!='u64' and 'E_HIA_TYPE' in str(e),'type gate');typed[typ]=str(e)
  else:require(typ=='u64','type gate');typed[typ]=v.sha256
 name='mixed_batch';xo=out/'mixed_batch.x86_64.o';xs=out/'mixed_batch.x86_64.so';ob=xelf(packets[0],[{'name':name,'offset':0,'size':len(packets[0]),'global':True}],[],text_alignment=16);xo.write_bytes(ob);run(['ld','-m','elf_x86_64','-shared','-z','defs','-z','noexecstack','-z','relro','-z','now','--build-id=none','--hash-style=both',xo,'-o',xs]);linked=xs.read_bytes();bd=bind_scalar_leaf_artifact(ob,linked,name);require(bd['text']==packets[0],'exact composed image binding')
 bad=bytearray(linked);bad[bd['binding']['linked_text_file_offset']]^=1
 try:bind_scalar_leaf_artifact(ob,bytes(bad),name)
 except ValueError as e:xneg=str(e)
 else:raise ValueError('wrong linked bytes accepted')
 xobs=out/'observer_x64';run(['gcc','-O2','-Wall','-Wextra','-Werror',HERE/'observer.c',HERE/'observer_x64.S','-ldl','-o',xobs]);fd=seal(linked)
 try:r=subprocess.run([str(xobs),'/proc/self/fd/'+str(fd),str(fixture),str(pf)],capture_output=True,timeout=60,pass_fds=(fd,));require(r.returncode==0 and not r.stderr,'x64 tuple failure '+r.stderr.decode(errors='replace')[-1200:])
 finally:os.close(fd)
 xstdout=r.stdout.decode();require('PASS tuple '+str(dataset['rows']) in xstdout,'x64 tuple complete')
 print('x64 tuple PASS',xstdout.splitlines()[-1],flush=True)
 ap=out/'mixed_batch.aarch64.o';aob=aelf(packets[1],[{'name':name,'offset':0,'size':len(packets[1]),'global':True}],[],text_alignment=16);ap.write_bytes(aob)
 # exact prior A64 binder and object decoder.
 previous=git(core,'show',PACKET_PRIOR+':'+PACKET_PREFIX+'qualify_a64.py');node=next(x for x in ast.parse(previous).body if isinstance(x,ast.FunctionDef) and x.name=='bind_producer');ns={'require':require,'pin':pin,'struct':struct};exec(compile(ast.Module(body=[node],type_ignores=[]),'exact_prior_bind_producer','exec'),ns);elf=load_source(core,'102d0f877c972e62794139859ed93f3a3776cb49','experiments/hia-binary64-sqrt-bits-1549-20261224/qualify_a64.py',out/'prior_a64_elf.py','prior_a64_elf').ELF
 root=cache/'root';usr=root/'usr';cross=usr/'aarch64-linux-gnu';libdir=cross/'lib';gcc=usr/'bin/aarch64-linux-gnu-gcc-14';qemu=usr/'bin/qemu-aarch64'
 pins={gcc:'fb743ca27a77466c91da66047eec879a615993feaabd860aaf3750e7b222b131',usr/'bin/aarch64-linux-gnu-ld.bfd':'bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a',libdir/'libc.a':'804402064b0766d3e379796ab1539081267fab63673f3585c21427a67867c812',usr/'lib/gcc-cross/aarch64-linux-gnu/14/libgcc.a':'60dbf748e1c310aa50300a33f30bf4ee070061071aee74a52cf115a7b8765e50',qemu:'73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943'}
 require(all(pin(p.read_bytes())['sha256']==h for p,h in pins.items()),'official toolchain identity')
 packages=json.loads((cache/'package-identities.json').read_bytes())
 for name,item in packages.items():
  p=cache/'downloads'/Path(item['Filename']).name;require(p.stat().st_size==int(item['Size']) and pin(p.read_bytes())['sha256']==item['SHA256'],'package identity')
 exe=out/'observer_a64';cmd=[gcc,'--sysroot='+str(root),'-B',str(cross/'bin')+'/','-B',str(usr/'lib/gcc-cross/aarch64-linux-gnu/14')+'/','-isystem',cross/'include','-L',libdir,'-O2','-static','-Wall','-Wextra','-Werror','-Wl,-z,noexecstack,--no-relax',HERE/'observer.c',HERE/'observer_a64.S',ao,ap,'-o',exe];run(cmd,env=dict(os.environ,LD_LIBRARY_PATH=str(usr/'lib/x86_64-linux-gnu')))
 eraw=exe.read_bytes();abind=ns['bind_producer'](elf,ao.read_bytes(),eraw);exeelf=elf(eraw,2);oe=elf(aob,1);require(oe.defs=={'mixed_batch':(0,len(packets[1]),1)} and oe.by['.rela.text'][5]==0 and oe.data(oe.by['.text'])==packets[1],'exact A64 object');off=exeelf.file_at(exeelf.defs['mixed_batch'][0],len(packets[1]));require(exeelf.defs['mixed_batch'][1]==len(packets[1]) and eraw[off:off+len(packets[1])]==packets[1],'exact A64 linked packet')
 bad=bytearray(eraw);bad[off]^=1
 try:decode(bytes(bad[off:off+len(packets[1])]),1,bodies[1])
 except ValueError as e:aneg=str(e)
 else:raise ValueError('wrong linked A64 packet accepted')
 caps=[(resource.RLIMIT_CPU,30,'Max cpu time'),(resource.RLIMIT_AS,256<<20,'Max address space'),(resource.RLIMIT_STACK,8<<20,'Max stack size'),(resource.RLIMIT_FSIZE,16<<20,'Max file size'),(resource.RLIMIT_NOFILE,32,'Max open files'),(resource.RLIMIT_CORE,0,'Max core file size')]
 def setup():
  for k,n,_ in caps:resource.setrlimit(k,(n,n))
 cmd=[qemu,'-cpu','max',exe,fixture,pf,str(abind['linked_text_file_offset']),str(abind['linked_text']['bytes']),str(abind['anchor_symbol_offset'])];proc=subprocess.Popen(list(map(str,cmd)),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={k:v for k,v in os.environ.items() if not k.startswith(('QEMU_','LD_'))},preexec_fn=setup)
 try:
  sel=selectors.DefaultSelector();sel.register(proc.stdout,selectors.EVENT_READ);require(sel.select(20),'guest readiness timeout');ready=proc.stdout.readline();require(ready==b'READY exact guest caps\n','guest readiness');lim=Path(f'/proc/{proc.pid}/limits').read_text().splitlines();observed={}
  for _,ncap,name in caps:
   row=next(v for v in lim if v.startswith(name))[len(name):].split();require(row[0]==row[1]==str(ncap),'actual host guest caps');observed[name]=[ncap,ncap]
  stdout,stderr=proc.communicate(b'Y',timeout=60);require(proc.returncode==0 and not stderr,'guest failure '+stderr.decode(errors='replace')[-1200:])
 finally:
  if proc.poll() is None:proc.kill();proc.wait(timeout=5)
 astdout=stdout.decode();require('PASS tuple '+str(dataset['rows']) in astdout and astdout.splitlines()[-1].endswith('producer '+str(calls)),'A64 tuple/producers complete')
 assets=[obj,so,ao,xo,xs,ap];zpath=out/'MACHINE_ARTIFACTS.zip'
 with zipfile.ZipFile(zpath,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as zz:
  for path in sorted(assets):
   zi=zipfile.ZipInfo(path.name,(2026,12,24,0,0,0));zi.external_attr=0o100644<<16;zz.writestr(zi,path.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 members={p.name:pin(p.read_bytes()) for p in assets}
 with zipfile.ZipFile(zpath) as zz:require({n:pin(zz.read(n)) for n in zz.namelist()}==members,'archive')
 require(eraw==exe.read_bytes() and xs.read_bytes()==linked,'image unchanged');_require_source_scope();require(not git(core,'status','--short'),'stock source changed')
 report={'status':'ACTUAL_FIVE_REGISTER_MIXED_NUMERIC_TUPLE_X64_A64_PASS','scope':'Explicit private bounded register tuple only; four exact prior scalar conversion results, two status codes, class, partial order losslessly packed. No external memory, owner, new ordinary ABI, typed/default or installed route. One private environment around all valid operations, exact raw reverse rejection branches unchanged; env restored, all flags caller-clobbered per ordinary ABI except saved FP state.','exact_core':CORE,'exact_tree':TREE,'dataset':dataset,'source':pin(src),'verified_core':pin(checked.canonical_bytes),'composition':composition,'packing_proof':proof,'exact_producer_VM_x64_A64_calls_each':calls,'producer_rows':pin(wire(rows)),'producer_x64_binding':binding,'producer_A64_binding':abind,'decoded_exact_packets':dec,'decoder_mutations':negative,'typed_original':typed,'actual_x64_packet_binding':bd['binding'],'x64_wrong_link_refusal':xneg,'actual_A64_packet_binding':{'file_offset':off,'text':pin(packets[1]),'no_relocations':True},'A64_wrong_link_refusal':aneg,'actual_x64_stdout':xstdout,'actual_A64_stdout':(ready+stdout).decode(),'guest_actual_caps':observed,'actual_x64_observer':pin((HERE/'observer_x64.S').read_bytes()),'actual_A64_observer':pin((HERE/'observer_a64.S').read_bytes()),'prior_A64_observer':pin(git(core,'show',PACKET_PRIOR+':'+PACKET_PREFIX+'observer_a64_abi.S')),'actual_toolchain_pins':{str(p.relative_to(root)):h for p,h in pins.items()},'actual_existing_verified_package_pins':{k:v['SHA256'] for k,v in packages.items()},'artifact_members':members,'archive':pin(zpath.read_bytes()),'physical_A64_execution':False,'ordinary_typed_admission':False,'whole_ISA_proved':False,'production_authority':False}
 raw=wire(report);require(not any(p in raw for p in (b'/workspace/',b'/home/',b'/tmp/')),'private paths');(out/'PUBLIC_REPORT.json.gz').write_bytes(gzip.compress(raw,mtime=0));print('PASS report',pin(raw),'A64',astdout.splitlines()[-1],flush=True)
if __name__=='__main__':main()
