"""Exact 33–64-op historical native planner text through unchanged HIAA64O1."""
if not __debug__:raise SystemExit("qualification requires active assertions")
import gzip,hashlib,json,os,struct,subprocess,sys,shutil,select,time,resource,random,itertools
from pathlib import Path
from custody import source_guard,owner_guard
CORE,D,ROOT,OLD=map(lambda s:Path(s).resolve(),sys.argv[1:5])
identity=source_guard(CORE);assert D.is_dir()
sha=lambda b:hashlib.sha256(b).hexdigest()
here=CORE/'experiments/hia_a64_native_stream_register64_dag_20261224'
prior=CORE/'experiments/hia_arm64_host_scalar_codegen_20261224'
raw=gzip.decompress((here/'GENERATION.json.gz').read_bytes());assert sha(raw)=='2bd3875109d9ebbf46bc4ca85b7e76506527b5190b48bffb91ee8eac333718ba'
g=json.loads(raw);assert g['accepted']==194 and g['pressure_refusals']==32
actual=(here/'A64_ACTUAL.json').read_bytes();readback=(here/'READBACK.json').read_bytes()
assert sha(actual)=='f74aa59cec3fb7206d05698c8c83dc643adecdba0532c192e24b01a141bc1a18' and sha(readback)=='bb1f60f125d5fcb2ed2f39ba44d8c031c7006fcbe6dbacc2176564b16da0c8f3'
assert json.loads(actual)['actual_planner_queries']==138143
usr=ROOT/'usr';cross=usr/'aarch64-linux-gnu';lib=cross/'lib';gcc=usr/'bin/aarch64-linux-gnu-gcc-14';ld=usr/'bin/aarch64-linux-gnu-ld';qemu=usr/'bin/qemu-aarch64'
observer=OLD/'observer'
pins={gcc:'fb743ca27a77466c91da66047eec879a615993feaabd860aaf3750e7b222b131',ld:'bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a',qemu:'73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943',lib/'libc.so.6':'ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac',lib/'ld-linux-aarch64.so.1':'393ca646b316f6cb31dc82dc72becff344bf6491458f98c07036fea73f1db55e',lib/'libc.a':'804402064b0766d3e379796ab1539081267fab63673f3585c21427a67867c812',usr/'lib/gcc-cross/aarch64-linux-gnu/14/libgcc.a':'60dbf748e1c310aa50300a33f30bf4ee070061071aee74a52cf115a7b8765e50',observer:'0ff5e251f21334b80f6371bc9a731bbfdf55e686b1c7b6360e4e75f86566840e'}
assert all(sha(k.read_bytes())==v for k,v in pins.items())
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct,compile_program_aarch64_direct
from hepta.hia_machine_aarch64_elf import write_elf_object
source=(CORE/'examples/hia_bootstrap/arm64_object_container.hepta').read_bytes();assert sha(source)=='bd5c8eeaa9afd8bcea54049acc9c0474bd63f5d4c44485c742d30bc5837736c6'
p=assemble_program(source);assert p.sha256=='fd156c076f04adfa4a6df382193aae175bcbb25e022144e60a16ec74bbe4d589';owner_guard()
image=emit_program_aarch64_direct(p,foreign_buffer_exports=(('f0',1<<20),));assert image.sha256=='1384502644942a8bb290b3d12679a91b8edd24e0f549d444daa8fdc39a9b67a2'
obj=D/'arm64_object_container.o';compile_program_aarch64_direct(image,program=p,output=obj)
dso=D/'arm64_object_container.so';vers=D/'exports.map';vers.write_text('{ global: f0; local: *; };\n')
build_env=dict(os.environ,LD_LIBRARY_PATH=str(usr/'lib/x86_64-linux-gnu'))
def run_build(command):
 z=subprocess.run(command,env=build_env,timeout=30,check=True,capture_output=True);assert not z.stdout and not z.stderr
run_build([str(ld),'-shared','-z','defs','-z','noexecstack','-z','relro','-z','now','--version-script',str(vers),'-soname','arm64_object_container.so','-rpath-link',str(lib),str(obj),str(lib/'libc.so.6'),'-o',str(dso)])
assert sha(dso.read_bytes())=='7ce773fb37f10a564387f722839ba7419a3bdcc99fd606439661ae338088b374'
caps=[(resource.RLIMIT_CPU,10,'Max cpu time'),(resource.RLIMIT_AS,256<<20,'Max address space'),(resource.RLIMIT_STACK,8<<20,'Max stack size'),(resource.RLIMIT_FSIZE,16<<20,'Max file size'),(resource.RLIMIT_NOFILE,32,'Max open files'),(resource.RLIMIT_CORE,0,'Max core file size')]
def setup():
 for k,n,_ in caps:resource.setrlimit(k,(n,n))
def execute(command,ready,name):
 assert shutil.disk_usage(D).free>=int(3.5*(1<<30))
 start=time.monotonic();proc=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={k:v for k,v in os.environ.items() if not k.startswith(('QEMU_','LD_'))},preexec_fn=setup);line=b''
 try:
  while len(line)<len(ready):
   wait=start+5-time.monotonic()
   if wait<=0 or not select.select([proc.stdout],[],[],wait)[0]:break
   b=os.read(proc.stdout.fileno(),1)
   if not b:break
   line+=b
   if not ready.startswith(line):break
  assert line==ready
  lines=Path(f'/proc/{proc.pid}/limits').read_text().splitlines();checks={}
  for _,n,k in caps:
   row=next(x for x in lines if x.startswith(k));tail=row[len(k):].split();assert tail[:2]==[str(n),str(n)];checks[k]=[n,n]
  out,err=proc.communicate(b'Y',timeout=max(.1,start+20-time.monotonic()));assert proc.returncode==0 and not err,(name,proc.returncode,err,out)
 finally:
  if proc.poll() is None:proc.kill();proc.wait(timeout=5)
 (D/(name+'.stdout')).write_bytes(line+out);(D/(name+'.stderr')).write_bytes(err)
 return out,{'host_caps':checks,'terminal_exit':0,'stdout':(line+out).decode(),'stderr_sha256':sha(err)}
magic=int.from_bytes(b'HIAA64O1','little')
def packet(name,code):return struct.pack('<8Q',magic,1,len(name),len(code),0,0,0,0)+name+code
def invoke(name,data,expect):
 folder=D/name;folder.mkdir();s=folder/'input';o=folder/'output';w=folder/'workspace';s.write_bytes(data)
 command=[str(qemu),'-cpu','max','-L',str(cross),'-E','LD_LIBRARY_PATH=/lib',str(observer),str(dso),str(s),str(o),str(w),'4104','8','90','165',str(lib/'libc.so.6')]
 out,rec=execute(command,b'ORIGINAL_RESOURCE_GATES_READY\n',name);r=json.loads(out);b=o.read_bytes();ws=w.read_bytes()
 assert r['abi_status']==0 and r['actual_abi_guards'] and r['source_unchanged'] and r['loaded_hia_glibc_before_after'] and r['actual_original_numeric_process_bounds'] and s.read_bytes()==data
 if expect is None:assert r['core_u32']==4294967293 and b==bytes([165])*4104 and ws==bytes([90])*8
 else:
  wanted=struct.pack('<Q',len(expect))+expect;assert r['core_u32']==0 and b==wanted+b'\xa5'*(4104-len(wanted)) and ws==struct.pack('<Q',len(wanted))
 rec.update(input_sha256=sha(data),output_sha256=sha(b),workspace_sha256=sha(ws),status=r['core_u32'],guest=r)
 return b[8:8+len(expect)] if expect is not None else None,rec
# Predetermined by source length and designated high id cases; no outcome-based search.
rows=g['actual_cases'];selection=[next(r for r in rows if len(r['ops'])==n and r['category']=='ordered_chain') for n in range(33,65)]
selection+= [r for r in rows if 'cross' in r['name'] and r not in selection]
assert len(selection)>=32 and len({r['name'] for r in selection})==len(selection)
MASK=(1<<64)-1
def expected(row,a,b):
 v=[a,b]
 for k,x,y in row['ops']:
  l,r=v[x],v[y];v.append((l+r if k==1 else l-r if k==2 else l*r if k==3 else l&r if k==4 else l|r if k==5 else l^r)&MASK)
 return v[row['result']]
rng=random.Random(202612241740)
reports=[]
for i,r in enumerate(selection):
 name=r['name'];code=b''.join(struct.pack('<I',int(w,16)) for w in r['words']);assert 4<=len(code)<=2464 and len(name)<=192
 # Hosted writer is solely byte oracle; serializer output is the actual linker input.
 ref=write_elf_object(code,[{'name':name,'offset':0,'size':len(code),'global':True}],[])
 actual,ser=invoke('serialize_'+name,packet(name.encode(),code),ref);target=D/(name+'.o');target.write_bytes(actual);exe=D/(name+'.observer');header=D/(name+'.h');fixture=D/(name+'.fixture')
 header.write_text(f'extern uint64_t {name}(uint64_t,uint64_t);\nstatic const uintptr_t funcs[]={{(uintptr_t){name}}};\n')
 pairs=list(itertools.product((0,1,2,1<<63,MASK),repeat=2))+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(32)]
 fixture.write_bytes(b'HIA64DAG'+struct.pack('<QQ',57,1)+b''.join(struct.pack('<8Q',0,a,b,0,0,0,0,expected(r,a,b)) for a,b in pairs))
 run_build([str(gcc),'--sysroot='+str(ROOT),'-B',str(cross/'bin')+'/','-B',str(usr/'lib/gcc-cross/aarch64-linux-gnu/14')+'/','-isystem',str(cross/'include'),'-L',str(lib),'-O2','-static','-Wall','-Wextra','-Werror','-Wl,-z,noexecstack,--no-relax','-I'+str(D),f'-DSUBJECT_HEADER="{name}.h"',str(here/'observe.c'),str(here/'abi.S'),str(target),'-o',str(exe)])
 linkfile=D/(name+'.link.json');z=subprocess.run([sys.executable,'-B',str(here/'verify_link.py'),str(target),str(exe),str(linkfile),sha(actual),name],capture_output=True,check=True,timeout=15);assert not z.stderr
 link=json.loads(linkfile.read_bytes());assert link['relocations']==0 and link['exact_linked_text_sha256']==sha(code)
 out,run=execute([str(qemu),'-cpu','max',str(exe),str(fixture),str(link['linked_text_file_offset']),str(link['text_bytes']),str(link['tree_symbol_offset']),'57'],b'READY exact guest caps\n','target_'+name)
 assert out==b'PASS rows=57 native_calls=57 full_loaded_text_equal=1 ABI=1\n'
 reports.append({'name':name,'source_core':r['core_sha256'],'ops':len(r['ops']),'text_sha256':sha(code),'object_sha256':sha(actual),'fixture_sha256':sha(fixture.read_bytes()),'serializer':ser,'link':link,'target':run});print(name,'PASS',flush=True)
code=b''.join(struct.pack('<I',int(w,16)) for w in selection[0]['words']);name=selection[0]['name'].encode();good=packet(name,code)
bad=[('magic',b'N'+good[1:]),('command',good[:8]+struct.pack('<Q',3)+good[16:]),('zero_name',good[:16]+bytes(8)+good[24:]),('name_cap',packet(b'a'*193,code)),('text_cap',packet(b'a',bytes(2468))),('unaligned',packet(name,code+b'x')),('reserved',good[:32]+struct.pack('<Q',1)+good[40:]),('missing',good[:-1]),('trailing',good+b'\x00'),('name_bad',packet(b'9bad',code))]
controls=[]
for name,raw in bad:
 _,r=invoke('refuse_'+name,raw,None);controls.append({'name':name,'receipt':r})
assert all(sha(k.read_bytes())==v for k,v in pins.items());assert source_guard(CORE)==identity
(D/'REPORT.json').write_text(json.dumps({'source_identity':identity,'historical_generation_sha256':sha(gzip.decompress((here/'GENERATION.json.gz').read_bytes())),'historical_guest_sha256':sha((here/'A64_ACTUAL.json').read_bytes()),'historical_readback_sha256':sha(readback),'source_container_sha256':sha(source),'core_container_sha256':p.sha256,'actual_container_object_sha256':image.sha256,'actual_container_dso_sha256':sha(dso.read_bytes()),'actual_objects':reports,'actual_atomic_refusals':controls,'historical_pressure_not_serialized':32,'actual_target_calls':len(reports)*57,'physical':False,'production':False},sort_keys=True,indent=2)+'\n')
