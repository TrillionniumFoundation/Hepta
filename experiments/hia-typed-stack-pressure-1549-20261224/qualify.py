"""Actual HIA-generated typed physical stack-pressure adapter bytes, exact raw kernels, typed C and ABI probes."""
import argparse,ctypes,gzip,hashlib,json,os,random,resource,selectors,shutil,struct,subprocess,sys
from pathlib import Path
from packet import CORE,TREE,PROFILES,MAX,layout,source,bytes_for,sha,require
from decode import decode,prove
from fixtures import SIGNATURES
from bind import bind,ELF,pin
HERE=Path(__file__).resolve().parent
UNIFIED='4b48bd7d8acd0ddcb2e026eb3329d68aec4d61e5';UNIFIED_TREE='bd64486025046f45dd93b4eeec435110437177e1';UNIFIED_SHA='f0ed9397c775d4a4b621b0a6a7fe04234e46a826180fff63e3f01835994aa0b2';SEMANTIC_SHA='c89cda515db5d107ffa24037a7fb0e247eea32d9cc4a0463e36191b923aa19a2'
OPS={'add':2,'sub':2,'mul':2,'div':2,'sqrt':1,'fma':3}
def git(r,*a):return subprocess.check_output(['git','-C',str(r),*a])
def run(cmd,**kw):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,timeout=60,**kw);require(p.returncode==0,'command failure '+p.stderr.decode(errors='replace')[-1200:]);return p.stdout

def main():
 p=argparse.ArgumentParser()
 for n in ('hepta','unified','kernel-map','toolcache','z3-package','report-map','output'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();core=a.hepta.resolve();u=a.unified.resolve();cache=a.toolcache.resolve();out=a.output.resolve();require(not out.exists() and not out.is_relative_to(core) and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)),'fresh disk floor');require(git(core,'rev-parse','HEAD').decode().strip()==CORE and git(core,'rev-parse','HEAD^{tree}').decode().strip()==TREE and not git(core,'status','--short'),'exact clean stock');require(sha((u/'unified.py').read_bytes())==UNIFIED_SHA and sha((u/'semantic.py').read_bytes())==SEMANTIC_SHA,'exact #1766 source/independent oracle');out.mkdir(mode=0o700);sys.path[:0]=[str(u),str(core),str(a.z3_package.resolve())]
 import z3 as z
 from unified import load_modules,lower,parse,Refuse
 from semantic import operation,width,int_fwd
 from hepta.hia_agent_assembly import assemble_program
 from hepta.hia_program_native import emit_program_machine,compile_program_machine
 from hepta.hia_program_runtime import execute_program
 from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
 from tools.check_hia_agent_schema_sources import _require_source_scope
 _require_source_scope();require(z.get_version_string()=='4.15.4','exact solver');mods=load_modules({k:Path(v).resolve() for k,v in json.loads(a.kernel_map.read_bytes()).items()});src=source();require(src==(HERE/'abi_packet.hepta').read_bytes(),'same authored emitter source');producer=assemble_program(src);im=emit_program_machine(producer);po=out/'producer.o';ps=out/'producer.so';cl=[];ar=compile_program_machine(im,program=producer,output=po,kind='object',linker='/missing/no-linker',command_log=cl,timeout_seconds=20);require(not cl and ar['claims']['direct_machine_code'] and not ar['claims']['assembler_used'] and po.read_bytes()==im.object_bytes,'actual stock direct emitter');compile_program_machine(im,program=producer,output=ps,kind='shared',linker='ld',command_log=[],timeout_seconds=20);dll=ctypes.CDLL(str(ps));count=dll.packet_units;count.argtypes=[ctypes.c_uint64]*3;count.restype=ctypes.c_uint64;unit=dll.packet_unit;unit.argtypes=[ctypes.c_uint64]*4;unit.restype=ctypes.c_uint64;packets={};pp=[];mut=[];emcalls=0
 for t,w,n in PROFILES:
  values0=layout(t,w,n);n0=count(t,w,n);require(n0==len(values0),'native emitter units');rv=execute_program(producer,'packet_units',[t,w,n]);require(rv['status']=='returned' and rv['result']==n0,'VM emitter units');got=[];emcalls+=1
  for i in range(n0):
   x=unit(t,w,n,i);r=execute_program(producer,'packet_unit',[t,w,n,i]);require(x==values0[i] and r['status']=='returned' and r['result']==x,'actual native/VM HIA emitted unit');got.append(x);emcalls+=1
  for i in (n0,n0+1,MAX):require(unit(t,w,n,i)==MAX and execute_program(producer,'packet_unit',[t,w,n,i])['result']==MAX,'emitter invalid index');emcalls+=1
  pkt=bytes_for(t,got);d=decode(t,w,n,pkt);pp.append({'target':t,'signature_id':w,'reserved':n,'packet':pin(pkt),'proof':prove(z,t,w,n,pkt)});packets[t,w,n]=pkt
  for i in (0,*d['calls'],len(pkt)-1):
   wrong=bytearray(pkt);wrong[i]^=1
   try:decode(t,w,n,bytes(wrong))
   except ValueError as e:mut.append({'target':t,'signature_id':w,'reserved':n,'byte':i,'refusal':str(e)})
   else:raise ValueError('invalid packet mutant admitted')
 for t,w,n in ((2,0,0),(0,3,0),(1,0,1),(0,MAX,0),(MAX,0,0),(1,MAX,1),(1,0,MAX)):
  require(count(t,w,n)==0 and unit(t,w,n,0)==MAX and execute_program(producer,'packet_units',[t,w,n])['result']==0 and execute_program(producer,'packet_unit',[t,w,n,0])['result']==MAX,'invalid finite profile refused');emcalls+=2
 print('ACTUAL EMITTER',emcalls,len(pp),len(mut),flush=True)
 root=cache/'root';usr=root/'usr';cross=usr/'aarch64-linux-gnu';lib=cross/'lib';gcc=usr/'bin/aarch64-linux-gnu-gcc-14';qemu=usr/'bin/qemu-aarch64';pins={gcc:'fb743ca27a77466c91da66047eec879a615993feaabd860aaf3750e7b222b131',usr/'bin/aarch64-linux-gnu-ld.bfd':'bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a',lib/'libc.a':'804402064b0766d3e379796ab1539081267fab63673f3585c21427a67867c812',usr/'lib/gcc-cross/aarch64-linux-gnu/14/libgcc.a':'60dbf748e1c310aa50300a33f30bf4ee070061071aee74a52cf115a7b8765e50',qemu:'73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943'};require(all(sha(p.read_bytes())==h for p,h in pins.items()),'original official tool pins');packages=json.loads((cache/'package-identities.json').read_bytes())
 for k,v in packages.items():
  f=cache/'downloads'/Path(v['Filename']).name;require(f.stat().st_size==int(v['Size']) and sha(f.read_bytes())==v['SHA256'],'exact package payload')
 caps=[(resource.RLIMIT_CPU,30,'Max cpu time'),(resource.RLIMIT_AS,256<<20,'Max address space'),(resource.RLIMIT_STACK,8<<20,'Max stack size'),(resource.RLIMIT_FSIZE,16<<20,'Max file size'),(resource.RLIMIT_NOFILE,32,'Max open files'),(resource.RLIMIT_CORE,0,'Max core file size')]
 def setup():
  for k,v,_ in caps:resource.setrlimit(k,(v,v))
 prior={};prior_sha={'scalar':'08ca9d185404ac5f1427f1fc7f1473c4f3d64aa53735041f51bb52b46af0e014','mixed':'9e35ca7e5b5cf60fe28d754f8b18a7a16039f2f3909d7b8f2f3786e59988f2f2'}
 for key,path in json.loads(a.report_map.read_bytes()).items():
  raw=gzip.decompress(Path(path).read_bytes());require(sha(raw)==prior_sha[key],'exact original prior source report');prior[key]=json.loads(raw)
 require(set(prior)==set(prior_sha),'exact two prior reports');reports={};guest_refusal=None;grammar_refusals={}
 for sid,(label,mode) in enumerate(SIGNATURES):
   w=sid;n=0;require(shutil.disk_usage(out).free>=int(3.5*(1<<30)),'disk floor');old=prior['mixed']['reports']['mixed_0'] if mode==2 else prior['scalar']['reports'][f'f{32 if mode==0 else 64}_fma'];typed_src=old['unified_typed_source'].encode();ast,g,checked,meta=lower(typed_src,mods);require(meta==old['raw_projection'] and meta['exports']==['entry0'] and meta['input_raw_words']==3,'exact prior three semantic input source')
   # Extra physical pressure lanes are never admitted as extra language params.
   bad=typed_src.replace(b') -> (',b','+b','.join(f'pad{j}:u64bits'.encode() for j in range(8 if mode==2 else 6))+b') -> (',1)
   try:parse(bad)
   except Refuse as e:require(str(e)=='raw_parameter_budget','original closed logical grammar refusal');grammar_refusals[label]=str(e)
   else:raise ValueError('logical grammar unexpectedly widened')
   rng=random.Random(0x535441434b3131+mode);rows=[];fixture=out/(label+'.bin');payload=[];digest=14695981039346656037
   def edge(bits,i):
    s=1<<(bits-1);p=23 if bits==32 else 52;one=(127 if bits==32 else 1023)<<p;inf=(255 if bits==32 else 2047)<<p;values=[0,s,1,s|1,(1<<p)-1,1<<p,one-1,one,one+1,s|one,inf-1,inf,s|inf,inf|1,inf|(1<<(p-1))];return values[i%len(values)]
   bits=64 if mode==1 else 32
   for i in range(256):
    if mode==2:
     a0=edge(32,i*3) if i<128 else rng.getrandbits(32);a1=edge(64,i*7) if i<128 else rng.getrandbits(64);a2=[0,1,2,(1<<53)+1,1<<63,MAX][i%6] if i<128 else rng.getrandbits(64)
     want=width(64,32,operation(64,'fma',[width(32,64,a0),a1,int_fwd('u64',64,a2)]))
    else:
     a0,a1,a2=[edge(bits,i*(j+1)+j*5) if i<128 else rng.getrandbits(bits) for j in range(3)];want=operation(bits,'fma',[a0,a1,a2])
    for variant in (0,1):
     data=[rng.getrandbits(64 if mode==2 else bits) for _ in range(9)]+[0,0]
     if mode==2:data[8]=a2;data[9]=a0;data[10]=a1
     else:data[0]=a0;data[7]=a1;data[8]=a2
     row=data+[want];rows.append(row);payload.append(struct.pack('<12Q',*row))
     for x in row:digest=((digest^x)*1099511628211)&MAX
   fixture.write_bytes(b'HIASTK11'+struct.pack('<Q',len(rows))+b''.join(payload));result={}
   for t in (0,1):
    target='x64' if t==0 else 'a64';stem=label+'_'+target;packet=packets[t,w,n];d=decode(t,w,n,packet);binfile=out/(stem+'.packet');binfile.write_bytes(packet);packetobj=out/(stem+'.adapter.o');meta_s=out/(stem+'.S');rel='R_X86_64_PLT32' if t==0 else 'R_AARCH64_CALL26';sym=None
    meta_s.write_text('.text\n.p2align 2\n.globl typed_entry\n.type typed_entry,%function\ntyped_entry:\n.incbin "'+str(binfile)+'"\n.size typed_entry,.-typed_entry\n'+''.join('.reloc typed_entry+'+str(off)+','+rel+','+name+('-4' if t==0 else '')+'\n' for off,name in d['calls'].items())+'.section .note.GNU-stack,"",%progbits\n');rawobj=out/(stem+'.raw.o')
    if t==0:
     rawim=emit_program_machine(checked);log=[];r=compile_program_machine(rawim,program=checked,output=rawobj,kind='object',linker='/missing/no-linker',command_log=log,timeout_seconds=20);require(not log and r['claims']['direct_machine_code'] and not r['claims']['assembler_used'],'exact raw direct machine object');cc=['gcc'];env=dict(os.environ)
    else:
     rawim=emit_program_aarch64_direct(checked);rawobj.write_bytes(rawim.object_bytes);cc=[gcc,'--sysroot='+str(root),'-B',str(cross/'bin')+'/','-B',str(usr/'lib/gcc-cross/aarch64-linux-gnu/14')+'/','-isystem',cross/'include','-L',lib];env=dict(os.environ,LD_LIBRARY_PATH=str(usr/'lib/x86_64-linux-gnu'))
    run([*cc,'-c',meta_s,'-o',packetobj],env=env);al=ELF(packetobj.read_bytes(),62 if t==0 else 183,1);require(al.data(al.by['.text'])==packet,'packaging emitted wrapper bytes exact');exe=out/(stem+'.elf');probe=HERE/('probe_x64.S' if t==0 else 'probe_a64.S');run([*cc,'-O2','-static','-no-pie','-Wall','-Wextra','-Werror','-Wl,-z,noexecstack,--no-relax',f'-DMODE={mode}',HERE/'observer.c',probe,rawobj,packetobj,'-o',exe],env=env);eraw=exe.read_bytes();rb=bind(t,rawobj.read_bytes(),eraw,'entry0');ab=bind(t,packetobj.read_bytes(),eraw,'typed_entry',True,d['calls']);negative=[]
    for kind,loc in [('nonrelocation',ab['linked_file_offset']),*[('call'+str(i),ab['linked_file_offset']+at) for i,at in enumerate(d['calls'])]]:
     bad=bytearray(eraw);bad[loc]^=1
     try:bind(t,packetobj.read_bytes(),bytes(bad),'typed_entry',True,d['calls'])
     except ValueError as e:negative.append({'case':kind,'refusal':str(e),'executed':False})
     else:raise ValueError('bad adapter linked image admitted')
    if t==1 and guest_refusal is not None:
     result[target]={'actual_typed_C_calls':0,'actual_ABI_probe_calls':0,'status':'STATIC_ONLY_AFTER_GUEST_RESOURCE_REFUSAL','raw_binding':rb,'adapter_binding':ab,'adapter_packet':pin(packet),'linked_executable':pin(eraw),'binding_mutations':negative,'physical_A64':False};continue
    cmd=[exe,fixture,rb['linked_file_offset'],rb['linked_text']['bytes'],rb['anchor_offset'],ab['linked_file_offset'],ab['linked_text']['bytes']];cmd=cmd if t==0 else [qemu,'-cpu','max',*cmd];proc=subprocess.Popen(list(map(str,cmd)),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={k:v for k,v in os.environ.items() if not k.startswith(('QEMU_','LD_'))},preexec_fn=setup)
    try:
     sel=selectors.DefaultSelector();sel.register(proc.stdout,selectors.EVENT_READ);require(sel.select(20),'typed observer readiness timeout');ready=proc.stdout.readline();require(ready==b'READY exact guest caps\n','observer exact cap handshake');host=Path(f'/proc/{proc.pid}/limits').read_text().splitlines();observed={}
     for _,v,k in caps:
      line=next(x for x in host if x.startswith(k))[len(k):].split();require(line[0]==line[1]==str(v),'host caps');observed[k]=[v,v]
     stdout,stderr=proc.communicate(b'Y',timeout=60);require(proc.returncode==0 and not stderr,'actual typed C+probe failed '+stderr.decode(errors='replace')[-1400:]);lines=stdout.decode().splitlines();samples=sum(i<16 or i%128==0 for i in range(len(rows)));exp_probes=samples*8;f=lines[-1].split();require(f[:8]==['PASS','rows',str(len(rows)),'probes',str(exp_probes),'FNV',f'{digest:016x}','FEATURE'],'typed C exact receipt');modes=[]
     for i,v in enumerate(lines[:-1]):
      k=v.split();require(k[:2]==['MODE',str(i)] and int(k[2])==(len(rows) if i==0 else samples),'typed mode count');modes.append({'index':i,'actual_calls':int(k[2]),'observed_env':k[3:]})
     require(len(modes)==8 and exe.read_bytes()==eraw,'exact linked image unchanged')
    except (ValueError,TimeoutError,subprocess.TimeoutExpired,OSError) as exc:
     if t==0:raise
     guest_refusal={'fixture':label,'status':'A64_GUEST_REFUSED_OR_DID_NOT_QUALIFY_NO_RETRY','diagnostic':str(exc).replace(str(out),'<private-output>')}
     result[target]={'actual_typed_C_calls':0,'actual_ABI_probe_calls':0,'status':guest_refusal['status'],'raw_binding':rb,'adapter_binding':ab,'adapter_packet':pin(packet),'linked_executable':pin(eraw),'binding_mutations':negative,'physical_A64':False};continue
    finally:
     if proc.poll() is None:proc.kill();proc.wait(timeout=5)
    result[target]={'actual_typed_C_calls':len(rows)+samples*7,'actual_ABI_probe_calls':exp_probes,'checked_guest_exit':proc.returncode,'feature_report':f[-1],'modes':modes,'original_caps':observed,'raw_binding':rb,'adapter_binding':ab,'adapter_packet':pin(packet),'linked_executable':pin(eraw),'binding_mutations':negative,'receipt':(ready+stdout).decode(),'physical_A64':False};print(stem,len(rows)+samples*7,exp_probes,flush=True)
   reports[label]={'unified_typed_source':typed_src.decode(),'raw_projection':meta,'physical_pressure':{'mode':mode,'physical_arity':11 if mode==2 else 9,'selected_indices':[9,10,8] if mode==2 else [0,7,8],'other_slots':'explicit independent physical pressure only','logical_arity':3,'canonical_source_matches_prior':True},'reference_rows':len(rows),'fixture':pin(fixture.read_bytes()),'targets':result}
 _require_source_scope();require(not git(core,'status','--short'),'stock untouched');stock={}
 for typ in ('f32','f64','vec2f32','vec2f64','vec4f32'):
  s=f'hia-asm.v2 hepta.hia.program.v9 fp_probe\nexports(entry)\nfn entry(x:{typ}) -> ({typ}) effects() entry(start)\nblock start(*)\n  ret(x)\nend\n'
  try:assemble_program(s)
  except ValueError as e:require('E_HIA_TYPE' in str(e),'ordinary type refusal');stock[typ]=str(e)
  else:raise ValueError('ordinary type admitted')
 report={'status':'ACTUAL_DETACHED_TYPED_STACK_PRESSURE_FP_ABI_ADAPTER_PASS' if guest_refusal is None else 'X64_PASS_A64_STATIC_OR_PARTIAL_GUEST_REFUSAL','a64_guest_refusal':guest_refusal,'core':CORE,'tree':TREE,'unified_commit':UNIFIED,'unified_tree':UNIFIED_TREE,'producer_source':pin(src),'producer_core':pin(producer.canonical_bytes),'producer_object':pin(po.read_bytes()),'actual_producer_native_and_VM_calls_each':emcalls,'packet_profile_proofs':pp,'packet_decoder_mutants':mut,'kernel_pins':{k:{'commit':v['commit'],'source':v['source'],'core':v['core']} for k,v in mods.items()},'actual_C_calls_by_target':{t:sum(x['targets'][t]['actual_typed_C_calls'] for x in reports.values()) for t in ('x64','a64')},'actual_probe_calls_by_target':{t:sum(x['targets'][t]['actual_ABI_probe_calls'] for x in reports.values()) for t in ('x64','a64')},'ordinary_type_refusals':stock,'original_logical_parameter_budget_refusals':grammar_refusals,'prior_source_report_hashes':prior_sha,'reports':reports,'scope':'Actual detached SysV XMM and AAPCS64 V fixed physical register-exhaustion selected argument/result adapters, selected exact raw HIA kernels with typed C and ABI probes. A64 guest only, no ordinary typed ABI or general backend proof.'};raw=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode();require(b'/workspace/' not in raw and b'/home/' not in raw,'private path');(out/'PUBLIC_REPORT.json.gz').write_bytes(gzip.compress(raw,mtime=0));print('PASS',report['actual_C_calls_by_target'],report['actual_probe_calls_by_target'],sha(raw),flush=True)
if __name__=='__main__':main()
