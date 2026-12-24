#!/usr/bin/env python3
"""Finite binary64 classification and partial order: stock emitter, closed packet, independent prior mathematical/Rust rows."""
import argparse,ctypes as C,fcntl,gzip,hashlib,importlib.util,json,os,resource,selectors,struct,subprocess,sys,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from decode import NAMES,pin,require,decode,controls
from generate_source import generate
from prove_order import prove
import random
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04';PRIOR='452807ef5013df89eccb1672aaa6de34cc153ebb';PP='experiments/hia-binary64-class-order-1549-20261224/'
PACKET_PRIOR='49765da3a3bfec834c7f4b8421827205740768d2';PACKET_PREFIX='experiments/hia-binary64-hardware-packet-1549-20261224/'
COALESCED='d5bb880f08a168c916cda32fc13ca75b53c87d59';COALP='experiments/hia-binary64-coalesced-1549-20261224/'
def wire(v):return (json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def git(r,*a):return subprocess.check_output(['git','-C',str(r),*a])
def run(a,**kw):
 r=subprocess.run(list(map(str,a)),capture_output=True,timeout=60,**kw);require(r.returncode==0,'command failed '+r.stderr.decode(errors='replace')[-1200:]);return r.stdout
def load_source(core,ref,path,dest,name):
 raw=git(core,'show',ref+':'+path);dest.write_bytes(raw);sp=importlib.util.spec_from_file_location(name,dest);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
def seal(raw):
 fd=os.memfd_create('hia-finite-conversion',os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING);require(os.write(fd,raw)==len(raw),'write');fcntl.fcntl(fd,1033,15);require(fcntl.fcntl(fd,1034)&15==15 and os.pread(fd,len(raw),0)==raw,'sealed identity');return fd
def main():
 p=argparse.ArgumentParser()
 for n in ['hepta','prior','toolcache','z3-package','rustc','output']:p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();core=a.hepta.resolve();prior=a.prior.resolve();out=a.output.absolute();cache=a.toolcache.resolve();require(not out.exists() and not out.is_relative_to(core),'fresh external output');require(git(core,'rev-parse','HEAD').decode().strip()==CORE and git(core,'rev-parse','HEAD^{tree}').decode().strip()==TREE and not git(core,'status','--short'),'exact stock source')
 out.mkdir(mode=0o700);report_raw=git(core,'show',PRIOR+':'+PP+'PUBLIC_SUMMARY.json');report=json.loads(report_raw);require(report_raw==(prior/'PUBLIC_SUMMARY.json').read_bytes(),'exact prior pure summary');require(git(core,'ls-tree',PRIOR,PP.rstrip('/'))==git(core,'ls-tree','6f4447b997216855929a8cbfe35ee8a0f8415a71',PP.rstrip('/')),'exact inherited pure tree')
 prior_mod=load_source(core,PRIOR,PP+'qualify_binary64.py',out/'prior_original.py','prior_original');prior_src=git(core,'show',PRIOR+':'+PP+'binary64_class_order.hepta');prior_proof=gzip.decompress(git(core,'show',PRIOR+':'+PP+'ACTUAL_BINARY64_CLASS_ORDER.json.gz'));pj=json.loads(prior_proof);require(pj['source']==pin(prior_src) and len(pj['actual_source_proof_queries'])==7 and all(v['actual']=='unsat' for v in pj['actual_source_proof_queries']),'prior pure proof')
 edges,ci,oi=prior_mod.datasets();cp=b''.join(struct.pack('<QI',x,prior_mod.oracle_class(x)) for x in ci);prior_order_packed=b''.join(struct.pack('<QQI',a,b,prior_mod.oracle_order(a,b)) for a,b in oi);require(pin(cp)==report['actual_native_classification_rows'] and pin(prior_order_packed)==report['actual_native_order_rows'],'exact original native row reconstruction')
 rng=random.Random(0x434d503132);S=1<<63;INF=0x7ff<<52;F=(1<<52)-1
 # Additional full exponent/sign strata, nearby mantissas, all NaN payload
 # selections and signed-zero pair controls with independent integer oracle.
 ci+= [s|(e<<52)|rng.getrandbits(52) for s in (0,S) for e in range(2048)]+[rng.getrandbits(64) for _ in range(32768)]
 # Additional explicit distinct sign/payload class strata; no RNG changes
 # to the independently frozen comparison pair dataset.
 class_payloads=[s|(1+(i<<38)) for s in (0,S) for i in range(4096)]+[s|INF|(1+(i<<39))|q for s in (0,S) for q in (0,1<<51) for i in range(2048)]
 require(len(class_payloads)==len(set(class_payloads))==16384,'explicit distinct payloads')
 ci+=class_payloads
 oi+= [(s|(e<<52)|f,s|(e<<52)|((f+1)&F)) for s in (0,S) for e in range(2048) for f in (rng.getrandbits(52),)]
 oi+= [(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(65536)]
 oi+= [(INF|rng.randrange(1,1<<52)|s,rng.getrandbits(64)) for s in (0,S) for _ in range(2048)]
 oi+= [(rng.getrandbits(64),INF|rng.randrange(1,1<<52)|s) for s in (0,S) for _ in range(2048)]
 datasets=[[(x,(0x137b00000000+i),prior_mod.oracle_class(x)) for i,x in enumerate(ci)],[(a,b,prior_mod.oracle_order(a,b)) for a,b in oi]]
 fixture=out/'order.bin'
 with fixture.open('xb') as f:
  f.write(b'HIACMPO1')
  for group in datasets:f.write(struct.pack('<Q',len(group)));f.write(b''.join(struct.pack('<3Q',*r) for r in group))
 # Independent original Rust numerical reference on every row.
 rust=a.rustc.resolve();rs=out/'rust.so';run([rust,'--edition=2024','--crate-type=cdylib','-C','opt-level=3','-C','panic=abort',HERE/'reference.rs','-o',rs]);rl=C.CDLL(str(rs));rfunc=[rl.ref_classify,rl.ref_partial_order];rfunc[0].argtypes=[C.c_uint64];rfunc[1].argtypes=[C.c_uint64,C.c_uint64]
 for fn in rfunc:fn.restype=C.c_uint32
 trace=[]
 for i,group in enumerate(datasets):
  got=[rfunc[i](*r[:i+1]) for r in group];require(got==[v for _,_,v in group],'actual independent Rust reference mismatch');trace.append(pin(b''.join(struct.pack('<I',x) for x in got)))
 sys.path[:0]=[str(core),str(a.z3_package.resolve())]
 from hepta.hia_agent_assembly import assemble_program
 from hepta.hia_program_runtime import execute_program
 from hepta.hia_program_native import emit_program_machine,compile_program_machine
 from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
 from hepta.hia_machine_elf import write_elf_object as xelf
 from hepta.hia_machine_aarch64_elf import write_elf_object as aelf
 from hepta.hia_safe_core_leaf_elf import bind_scalar_leaf_artifact
 from tools.check_hia_agent_schema_sources import _require_source_scope
 import z3 as z
 _require_source_scope();src=(HERE/'packet_emit.hepta').read_bytes();require(src==generate().encode(),'exact deterministic HIA source');checked=assemble_program(src);require(set(checked.as_dict()['exports'])=={'packet_unit','packet_units'},'exact exports')
 prior_checked=assemble_program(prior_src);require(pin(prior_checked.canonical_bytes)==report['verified_core'],'prior canonical source');pro=prove(z,prior_mod,prior_checked)
 im=emit_program_machine(checked);o=out/'producer.x86_64.o';so=out/'producer.x86_64.so';log=[];rr=compile_program_machine(im,program=checked,output=o,kind='object',linker='/missing/no-linker',command_log=log,timeout_seconds=20);require(not log and im.object_bytes==o.read_bytes() and rr['claims']['direct_machine_code'] and not rr['claims']['assembler_used'],'direct producer object');compile_program_machine(im,program=checked,output=so,kind='shared',linker='ld',command_log=[],timeout_seconds=20)
 eb=load_source(core,COALESCED,COALP+'elf_binding.py',out/'prior_elf_binding.py','prior_elf_binding');eb.EXPORTS=('packet_units','packet_unit');binding=eb.bind_linked_text(o.read_bytes(),so.read_bytes());er,en,ed,est=eb.elf(so.read_bytes(),62,3);tx=ed(en.index('.text'));anchor=next(v for v in eb.symbol_table(er,en,ed,est,'.dynsym') if v['name']=='packet_units');lib=C.CDLL(str(so));u=lib.packet_unit;u.argtypes=[C.c_uint64]*3;u.restype=C.c_uint64;s=lib.packet_units;s.argtypes=[C.c_uint64]*2;s.restype=C.c_uint64;addr=C.cast(s,C.c_void_p).value-(anchor['value']-er[en.index('.text')][3]);require(C.string_at(addr,len(tx))==tx,'producer loaded text')
 calls=0;rows=[];packets={};dec={};negative=[]
 def both(name,args,fn):
  nonlocal calls
  v=fn(*args);r=execute_program(checked,name,args);require(r['status']=='returned' and r['result']==v,'producer VM/native differs');rows.append((name,args,v));calls+=1;return v
 packet_fixture=out/'packets.bin'
 with packet_fixture.open('xb') as f:
  f.write(b'HIAIQPKT')
  for t in range(2):
   for op,name in enumerate(NAMES):
    count=both('packet_units',[t,op],s);require(0<count<256,'bounded unit count');units=[both('packet_unit',[t,op,i],u) for i in range(count)];pbytes=bytes(units) if t==0 else struct.pack('<'+'I'*count,*units);f.write(struct.pack('<Q',count)+pbytes);packets[t,op]=pbytes;dec[f'{t}:{name}']=decode(pbytes,t,op);negative+=controls(pbytes,t,op)
    for i in [count,count+1,(1<<64)-1]:require(both('packet_unit',[t,op,i],u)==(1<<64)-1,'wrong index')
 for t,op in [(2,0),((1<<64)-1,0),(0,2),(1,2),(0,(1<<64)-1),((1<<64)-1,(1<<64)-1)]:require(both('packet_units',[t,op],s)==0 and both('packet_unit',[t,op,0],u)==(1<<64)-1,'wrong selector')
 require(C.string_at(addr,len(tx))==tx,'producer text changed')
 arm=emit_program_aarch64_direct(checked);ao=out/'producer.aarch64.o';ao.write_bytes(arm.object_bytes)
 # Exact ordinary typed gate rejection preserved.
 typed={}
 for typ in ['u64','f32','f64','vec4f32']:
  try:v=assemble_program(f'hia-asm.v2 hepta.hia.program.v9 fp_probe\nexports(entry)\nfn entry(x:{typ}) -> ({typ}) effects() entry(start)\nblock start(*)\n  ret(x)\nend\n')
  except ValueError as e:require(typ!='u64' and 'E_HIA_TYPE' in str(e),'type gate');typed[typ]=str(e)
  else:require(typ=='u64','type gate');typed[typ]=v.sha256
 obs=out/'observer.so';require((HERE/'observer_x64.c').read_bytes()==git(core,'show',PACKET_PRIOR+':'+PACKET_PREFIX+'observer_x64.c'),'original observer changed');run(['gcc','-shared','-fPIC','-O2','-fomit-frame-pointer','-msse2','-Wall','-Wextra','-Werror',HERE/'observer_x64.c','-o',obs]);ol=C.CDLL(str(obs));ol.supported_mxcsr_mask.restype=C.c_uint32;mask=ol.supported_mxcsr_mask();modes=[v for v in [0x1f80,0x3f80,0x5f80,0x7f80,0x9fc0,0x1f9f,0xdfff,0,0x6000] if not v&~mask]
 class O(C.Structure):_fields_=[('result',C.c_uint64),('sp_before',C.c_uint64),('sp_after',C.c_uint64),('gpr_ok',C.c_uint64),('before',C.c_uint32),('after',C.c_uint32),('original',C.c_uint32),('restored',C.c_uint32)]
 FN=C.CFUNCTYPE(C.c_uint64,C.c_uint64,C.c_uint64);ol.observe_leaf.argtypes=[FN,C.c_uint64,C.c_uint64,C.c_uint32,C.POINTER(O)];ol.observe_leaf.restype=C.c_int
 libs=[];fds=[];funcs=[];assets=[o,so,ao];consumer={};apaths=[];stats=[]
 for op,name in enumerate(NAMES):
  export='hw_'+name;raw=packets[0,op];ob=xelf(raw,[{'name':export,'offset':0,'size':len(raw),'global':True}],[],text_alignment=16);obp=out/(export+'.x86_64.o');obp.write_bytes(ob);sp=out/(export+'.x86_64.so');run(['ld','-m','elf_x86_64','-shared','-z','defs','-z','noexecstack','-z','relro','-z','now','--build-id=none','--hash-style=both',obp,'-o',sp]);linked=sp.read_bytes();b=bind_scalar_leaf_artifact(ob,linked,export);require(b['text']==raw,'exact leaf');bad=bytearray(linked);bad[b['binding']['linked_text_file_offset']]^=1
  try:bind_scalar_leaf_artifact(ob,bytes(bad),export)
  except ValueError as e:refusal=str(e)
  else:raise ValueError('mutated link accepted')
  fd=seal(linked);fds.append(fd);cl=C.CDLL('/proc/self/fd/'+str(fd));libs.append(cl);fn=FN((export,cl));ptr=C.cast(fn,C.c_void_p).value;require(C.string_at(ptr,len(raw))==raw,'loaded leaf')
  perms=next(line.split()[1] for line in Path('/proc/self/maps').read_text().splitlines() if (lambda xs:xs[0]<=ptr and ptr+len(raw)<=xs[1])([int(v,16) for v in line.split()[0].split('-')]));require(perms.startswith('r-x'),'RX mapping')
  funcs.append((fn,ptr,raw));consumer[name]={'linked':pin(linked),'object':pin(ob),'binding':b['binding'],'wrong_link_refusal':refusal,'RX':perms,'sealed':True}
  ar=packets[1,op];arob=aelf(ar,[{'name':export,'offset':0,'size':len(ar),'global':True}],[],text_alignment=16);ap=out/(export+'.aarch64.o');ap.write_bytes(arob);apaths.append(ap);assets += [obp,sp,ap]
  stats.append({'base':0,'canary':0,'digest':hashlib.sha256()})
 seen_modes={m:0 for m in modes};abi=O()
 for op,group in enumerate(datasets):
  for j,row in enumerate(group):
   x,y,want=row;fn,ptr,pbytes=funcs[op]
   for m in modes if j<512 or j%1024==0 else [0x1f80]:
    require(ol.observe_leaf(fn,x,y,m,C.byref(abi))==0 and abi.result==want and abi.before==abi.after==m and abi.original==abi.restored and abi.sp_before==abi.sp_after and abi.gpr_ok==1,'actual x64 result/env/ABI differs '+str((j,op,m,hex(x),hex(y),hex(abi.result),hex(want))));seen_modes[m]+=1;st=stats[op];st['base' if m==0x1f80 else 'canary']+=1;st['digest'].update(struct.pack('<4Q',x,y,abi.result,m))
 for i,(f,ptr,pbytes) in enumerate(funcs):require(C.string_at(ptr,len(pbytes))==pbytes,'leaf text changed');stats[i]['digest']=stats[i]['digest'].hexdigest()
 for fd in fds:os.close(fd)
 print('X64 PASS',calls,stats,flush=True)
 # Original A64 ELF producer binder (exact previous code), independent packet table linking.
 import ast
 previous=git(core,'show',PACKET_PRIOR+':'+PACKET_PREFIX+'qualify_a64.py');node=next(x for x in ast.parse(previous).body if isinstance(x,ast.FunctionDef) and x.name=='bind_producer');ns={'require':require,'pin':pin,'struct':struct};exec(compile(ast.Module(body=[node],type_ignores=[]),'exact_prior_bind_producer','exec'),ns);elf=load_source(core,'102d0f877c972e62794139859ed93f3a3776cb49','experiments/hia-binary64-sqrt-bits-1549-20261224/qualify_a64.py',out/'prior_a64_elf.py','prior_a64_elf').ELF
 root=cache/'root';usr=root/'usr';cross=usr/'aarch64-linux-gnu';libdir=cross/'lib';gcc=usr/'bin/aarch64-linux-gnu-gcc-14';qemu=usr/'bin/qemu-aarch64'
 pins={gcc:'fb743ca27a77466c91da66047eec879a615993feaabd860aaf3750e7b222b131',usr/'bin/aarch64-linux-gnu-ld.bfd':'bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a',libdir/'libc.a':'804402064b0766d3e379796ab1539081267fab63673f3585c21427a67867c812',usr/'lib/gcc-cross/aarch64-linux-gnu/14/libgcc.a':'60dbf748e1c310aa50300a33f30bf4ee070061071aee74a52cf115a7b8765e50',qemu:'73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943'}
 require(all(pin(p.read_bytes())['sha256']==h for p,h in pins.items()),'official toolchain identity')
 packages=json.loads((cache/'package-identities.json').read_bytes())
 for name,item in packages.items():
  p=cache/'downloads'/Path(item['Filename']).name;require(p.stat().st_size==int(item['Size']) and pin(p.read_bytes())['sha256']==item['SHA256'],'package identity')
 abi=git(core,'show',PACKET_PRIOR+':'+PACKET_PREFIX+'observer_a64_abi.S');require(abi==git(core,'show',CORE+':experiments/hia_arm64_binary64_leaf_20261224/android_fp_observer.S') and abi.count(b'.endmacro\n')==1,'exact retained ABI source');abi_gnu=out/'observer_a64_abi.S';abi_gnu.write_bytes(abi.replace(b'.endmacro\n',b'.endm\n',1))
 exe=out/'observer_a64';cmd=[gcc,'--sysroot='+str(root),'-B',str(cross/'bin')+'/','-B',str(usr/'lib/gcc-cross/aarch64-linux-gnu/14')+'/','-isystem',cross/'include','-L',libdir,'-O2','-static','-Wall','-Wextra','-Werror','-Wl,-z,noexecstack,--no-relax',HERE/'observer_a64.c',abi_gnu,ao,*apaths,'-o',exe];run(cmd,env=dict(os.environ,LD_LIBRARY_PATH=str(usr/'lib/x86_64-linux-gnu')))
 eraw=exe.read_bytes();abind=ns['bind_producer'](elf,ao.read_bytes(),eraw);exeelf=elf(eraw,2);ab={};aneg=[]
 for op,path in enumerate(apaths):
  ob=elf(path.read_bytes(),1);raw=ob.data(ob.by['.text']);export='hw_'+NAMES[op];require(raw==packets[1,op] and ob.defs=={export:(0,len(raw),1)} and ob.by['.rela.text'][5]==0,'A64 exact object');off=exeelf.file_at(exeelf.defs[export][0],len(raw));require(exeelf.defs[export][1]==len(raw) and eraw[off:off+len(raw)]==raw,'A64 exact linked packet');ab[NAMES[op]]={'object':pin(path.read_bytes()),'linked_text':pin(raw),'file_offset':off,'no_relocations':True}
  bad=bytearray(eraw);bad[off]^=1
  try:decode(bytes(bad[off:off+len(raw)]),1,op)
  except ValueError as e:aneg.append({'mutant':export,'refusal':str(e),'executed':False})
  else:raise ValueError('wrong linked packet accepted')
 for off in [abind['linked_text_file_offset'],abind['linked_text_file_offset']+abind['actual_original_CALL26'][0]['offset']]:
  bad=bytearray(eraw);bad[off]^=1
  try:ns['bind_producer'](elf,ao.read_bytes(),bytes(bad))
  except ValueError as e:aneg.append({'mutant':'producer','refusal':str(e),'executed':False})
  else:raise ValueError('wrong linked producer accepted')
 caps=[(resource.RLIMIT_CPU,30,'Max cpu time'),(resource.RLIMIT_AS,256<<20,'Max address space'),(resource.RLIMIT_STACK,8<<20,'Max stack size'),(resource.RLIMIT_FSIZE,16<<20,'Max file size'),(resource.RLIMIT_NOFILE,32,'Max open files'),(resource.RLIMIT_CORE,0,'Max core file size')]
 def setup():
  for k,n,_ in caps:resource.setrlimit(k,(n,n))
 cmd=[qemu,'-cpu','max',exe,fixture,packet_fixture,str(abind['linked_text_file_offset']),str(abind['linked_text']['bytes']),str(abind['anchor_symbol_offset'])];proc=subprocess.Popen(list(map(str,cmd)),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={k:v for k,v in os.environ.items() if not k.startswith(('QEMU_','LD_'))},preexec_fn=setup)
 try:
  sel=selectors.DefaultSelector();sel.register(proc.stdout,selectors.EVENT_READ);require(sel.select(20),'guest readiness timeout');ready=proc.stdout.readline();require(ready==b'READY exact guest caps\n','actual guest readiness');lim=Path(f'/proc/{proc.pid}/limits').read_text().splitlines();observed={}
  for _,ncap,name in caps:
   rr=next(x for x in lim if x.startswith(name))[len(name):].split();require(rr[0]==rr[1]==str(ncap),'host guest cap mismatch');observed[name]=[ncap,ncap]
  stdout,stderr=proc.communicate(b'Y',timeout=60);require(proc.returncode==0 and not stderr,'guest failed '+stderr.decode(errors='replace')[-1000:])
 finally:
  if proc.poll() is None:proc.kill();proc.wait(timeout=5)
 lines=stdout.decode().splitlines();require(lines[-1]==f'PASS producer {calls} all_loaded_pre_post exact_ABI_env','guest producer count')
 armstats={};armm=[]
 for line in lines[:-1]:
  v=line.split()
  if v[0]=='MODE':armm.append(v[1:])
  elif v[0]=='PASS':armstats[v[1]]={'base':int(v[2]),'canary':int(v[3]),'FNV':v[4]}
  else:raise ValueError('guest unexpected row')
 require(set(armstats)==set(NAMES) and len(armm)==8 and all(armstats[name]['base']==len(datasets[i]) for i,name in enumerate(NAMES)),'guest base count')
 require(eraw==exe.read_bytes() and ao.read_bytes()==arm.object_bytes,'guest file changed')
 zpath=out/'MACHINE_ARTIFACTS.zip'
 with zipfile.ZipFile(zpath,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as zipf:
  for path in sorted(assets):
   zi=zipfile.ZipInfo(path.name,(2026,12,24,0,0,0));zi.external_attr=0o100644<<16;zipf.writestr(zi,path.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 members={p.name:pin(p.read_bytes()) for p in assets}
 with zipfile.ZipFile(zpath) as zf:require({n:pin(zf.read(n)) for n in zf.namelist()}==members,'archive identity')
 _require_source_scope();require(not git(core,'status','--short'),'stock source changed')
 result={'status':'ACTUAL_FINITE_HIA_HARDWARE_PARTIAL_ORDER_AND_INTEGER_CLASS_X64_A64_GUEST_PASS','scope':'two explicit raw-u64 integer-register code u32 exports; exact pure classification and IEEE partial order, not total order/minmax; comparator private FP environment, classification integer only; no typed/default/production or installed route','exact_core':CORE,'exact_tree':TREE,'prior_exact':PRIOR,'prior_report':pin(report_raw),'prior_original_native_rows':{'classify':pin(cp),'partial_order':pin(prior_order_packed)},'prior_exact_proof':pin(prior_proof),'actual_fixture':pin(fixture.read_bytes()),'actual_rows':dict(zip(NAMES,map(len,datasets))),'actual_additional_distinct_class_payloads':len(class_payloads),'actual_class_specific_distinct_payloads':len(set(ci)),'actual_Rust_reference_traces':dict(zip(NAMES,trace)),'actual_Rust_reference_binary':pin(rs.read_bytes()),'source':pin(src),'verified_core':pin(checked.canonical_bytes),'source_obligations':pro,'mathematical_refinement':'Exact integer threshold classification of magnitude bits. IEEE partial order from UCOMISD CF/ZF/PF or FCMP N/Z/V: unordered priority after equal and less, signed zeros equal. All saved caller FP status/control bits restored, caller-clobbered flags not part of preserved ABI. Conditional on selected ISA semantics; no whole ISA or silicon proof.','producer_calls_each_VM_x64_A64':calls,'producer_rows':pin(wire(rows)),'x64_producer_binding':binding,'packet_decoding':dec,'decoder_negatives':negative,'ordinary_type_controls':typed,'x64_loaded_consumers':consumer,'actual_x64_stats':dict(zip(NAMES,stats)),'x64_supported_mxcsr_mask':mask,'actual_x64_modes':seen_modes,'actual_A64_guest_stats':armstats,'actual_guest_stdout':(ready+stdout).decode(),'actual_A64_modes':armm,'A64_producer_binding':abind,'A64_consumer_bindings':ab,'A64_link_negatives':aneg,'A64_actual_caps':observed,'A64_toolchain_pins':{str(p.relative_to(root)):v for p,v in pins.items()},'A64_existing_verified_package_pins':{k:v['SHA256'] for k,v in packages.items()},'A64_QEMU_version':run([qemu,'--version']).decode().splitlines()[0],'A64_original_ABI_source':pin(abi),'A64_test_only_GNU_macro_translation':pin(abi_gnu.read_bytes()),'artifact_members':members,'archive':pin(zpath.read_bytes()),'physical_A64_execution':False,'typed_FP_admission':False,'whole_ISA_proved':False,'production_authority':False}
 r=wire(result);require(not any(x in r for x in (b'/workspace/',b'/home/',b'/tmp/')),'private paths');(out/'PUBLIC_REPORT.json.gz').write_bytes(gzip.compress(r,mtime=0));print('PASS report',pin(r),'A64',armstats,'producer',calls,'decoder negative',len(negative),flush=True)
if __name__=='__main__':main()
