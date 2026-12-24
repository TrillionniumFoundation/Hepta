"""Exact #1761 native raw descriptors through unchanged A64 planner and HIAA64O1."""
if not __debug__:raise SystemExit("qualification requires active assertions")
import gzip,hashlib,json,os,struct,subprocess,sys,shutil,select,time,resource,random,itertools
from pathlib import Path
from custody import source_guard,owner_guard
CORE,D,ROOT,OLD=map(lambda s:Path(s).resolve(),sys.argv[1:5])
identity=source_guard(CORE);assert D.is_dir()
sha=lambda b:hashlib.sha256(b).hexdigest()
here=CORE/'experiments/hia_a64_native_wide_pure_dag_20261224'
prior=CORE/'experiments/hia_arm64_authored_stream_register_dag_20261224'
from source import load_rows,planner_input,parse_guest,expected
rows,historical=load_rows(D/'input');assert len(rows)==41
for k,v in {'observe.c':'ec995f610a0ffcfb15159b2a8cef65daa98e493a01967cc0b60b65f79022f018','abi.S':'06f81b061752809e9937785a05c615eb4c866397c762642cb330c1f933dfe118','verify_link.py':'3587724308e3bc3ffb938093089503857e7107910f9974a7773bde1048cd5bab'}.items():assert sha((here/k).read_bytes())==v
assert sha((prior/'planner_guest.c').read_bytes())=='54d6c0e9aad1144defdc91766eae887f4d379ff5d6858813b7ad8458bf48ffa3'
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
 start=time.monotonic();proc=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={k:v for k,v in os.environ.items() if not k.startswith(('QEMU_','LD_'))},preexec_fn=setup);line=b'';checks=None;released=False
 try:
  while len(line)<len(ready):
   wait=start+5-time.monotonic()
   if wait<=0 or not select.select([proc.stdout],[],[],wait)[0]:break
   b=os.read(proc.stdout.fileno(),1)
   if not b:break
   line+=b
   if not ready.startswith(line):break
  if line==ready:
   lines=Path(f'/proc/{proc.pid}/limits').read_text().splitlines();checks={}
   for _,n,k in caps:
    row=next(x for x in lines if x.startswith(k));tail=row[len(k):].split();assert tail[:2]==[str(n),str(n)];checks[k]=[n,n]
   released=True
  out,err=proc.communicate(b'Y' if released else b'',timeout=max(.1,start+20-time.monotonic()))
 except (subprocess.TimeoutExpired,FileNotFoundError,StopIteration):
  proc.kill();out,err=proc.communicate(timeout=5)
 finally:
  if proc.poll() is None:proc.kill();proc.wait(timeout=5)
 (D/(name+'.stdout')).write_bytes(line+out);(D/(name+'.stderr')).write_bytes(err)
 rec={'host_caps':checks,'terminal_exit':proc.returncode,'actual_ready':line==ready,'released':released,'stdout':(line+out).decode(errors='replace'),'stderr_sha256':sha(err),'stderr':err.decode(errors='replace')}
 (D/(name+'.gate.json')).write_text(json.dumps(rec,sort_keys=True,indent=2)+'\n')
 if proc.returncode!=0 or not released or err:raise SystemExit('terminal first original gate refusal; no retry: '+name+' '+str(rec))
 return out,rec
flags=[str(gcc),'--sysroot='+str(ROOT),'-B',str(cross/'bin')+'/','-B',str(usr/'lib/gcc-cross/aarch64-linux-gnu/14')+'/','-isystem',str(cross/'include'),'-L',str(lib),'-O2','-static','-Wall','-Wextra','-Werror','-Wl,-z,noexecstack,--no-relax']
# Fresh exact original stock #1723 planner object, no substitute target emitter.
planner_source=(prior/'stream_register_a64.hepta').read_bytes();assert sha(planner_source)=='f5c830094e990aeff17ed325b9ff630da640aeb5183ab10eed007c40c5fd5c7d'
planner_core=assemble_program(planner_source);assert planner_core.sha256=='2d579a706b3d08e2471021b300cb24fdcd63b32b767dbd429925e433877216be';owner_guard()
native=emit_program_aarch64_direct(planner_core);assert native.sha256=='ce1ea14053b7ce4ce9dbf6a15f46fd6bcfc5af2a694c838c2383d9663207c4e1'
plannerobj=D/'planner.o';compile_program_aarch64_direct(native,program=planner_core,output=plannerobj)
planner=D/'planner.elf';run_build(flags+[str(prior/'planner_guest.c'),str(plannerobj),'-o',str(planner)])
linkpath=D/'planner.link.json';z=subprocess.run([sys.executable,'-B',str(here/'verify_link.py'),str(plannerobj),str(planner),str(linkpath),native.sha256,'frontier'],capture_output=True,check=True,timeout=15);assert not z.stderr
plink=json.loads(linkpath.read_bytes());assert plink['all_exact_function_spans']==13 and plink['internal_CALL26']==15 and plink['external_abort_CALL26']==9
fixture=D/'planner.fixture';fixture.write_bytes(planner_input(rows))
body,pg=execute([str(qemu),'-cpu','max',str(planner),str(fixture),str(plink['linked_text_file_offset']),str(plink['text_bytes']),str(plink['tree_symbol_offset']),str(len(rows))],b'ORIGINAL_RESOURCE_GATES_READY\n','planner')
actual,neg=parse_guest(body,rows);assert len(actual)==41 and all(x['all_input_ordered_expression_identity'] for x in actual)
pg.pop('stdout');pg['stdout_sha256']=sha(b'ORIGINAL_RESOURCE_GATES_READY\n'+body);assert len(actual)==41
print('actual planner',len(actual),'malformed controls',neg,'PASS',flush=True)
magic=int.from_bytes(b'HIAA64O1','little')
def invoke(name,data,expect):
 folder=D/name;folder.mkdir();s=folder/'input';o=folder/'output';w=folder/'workspace';s.write_bytes(data)
 command=[str(qemu),'-cpu','max','-L',str(cross),'-E','LD_LIBRARY_PATH=/lib',str(observer),str(dso),str(s),str(o),str(w),'4104','8','90','165',str(lib/'libc.so.6')]
 out,rec=execute(command,b'ORIGINAL_RESOURCE_GATES_READY\n',name);r=json.loads(out);b=o.read_bytes();ws=w.read_bytes()
 assert r['abi_status']==0 and r['actual_abi_guards'] and r['source_unchanged'] and r['loaded_hia_glibc_before_after'] and r['actual_original_numeric_process_bounds'] and s.read_bytes()==data
 if expect is None:assert r['core_u32']==4294967293 and b==b'\xa5'*4104 and ws==b'\x5a'*8
 else:
  wanted=struct.pack('<Q',len(expect))+expect;assert r['core_u32']==0 and b==wanted+b'\xa5'*(4104-len(wanted)) and ws==struct.pack('<Q',len(wanted))
 rec.update(input_sha256=sha(data),output_sha256=sha(b),workspace_sha256=sha(ws),status=r['core_u32'],guest=r)
 return b[8:8+len(expect)] if expect is not None else None,rec
def packet(name,code):return struct.pack('<8Q',magic,1,len(name),len(code),0,0,0,0)+name+code
rng=random.Random(202612241761);reports=[]
for r in actual:
 name=r['name'];export=r['export_name'];code=b''.join(struct.pack('<I',int(w,16)) for w in r['actual_words']);assert len(code)<=2464
 ref=write_elf_object(code,[{'name':export,'offset':0,'size':len(code),'global':True}],[])
 ob,rec=invoke('serialize_'+name,packet(export.encode(),code),ref);target=D/(name+'.o');target.write_bytes(ob);exe=D/(name+'.observer');header=D/(name+'.h');fp=D/(name+'.fixture')
 header.write_text(f'extern uint64_t {export}(uint64_t,uint64_t);\nstatic const leaf_fn funcs[]={{{export}}};\n')
 pairs=list(itertools.product((0,1,2,1<<63,(1<<64)-1),repeat=2))+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(32)]
 fp.write_bytes(b'HIAWDAG1'+struct.pack('<2Q',57,1)+b''.join(struct.pack('<5Q',0,a,b,0x123456789abcdef0,expected(r,a,b)) for a,b in pairs))
 run_build(flags+['-I'+str(D),f'-DSUBJECT_HEADER="{name}.h"',str(here/'observe.c'),str(here/'abi.S'),str(target),'-o',str(exe)])
 linkpath=D/(name+'.link.json');z=subprocess.run([sys.executable,'-B',str(here/'verify_link.py'),str(target),str(exe),str(linkpath),sha(ob),export],capture_output=True,check=True,timeout=15);assert not z.stderr
 link=json.loads(linkpath.read_bytes());assert link['relocations']==0 and link['all_exact_function_spans']==1 and link['exact_linked_text_sha256']==sha(code)
 out,run=execute([str(qemu),'-cpu','max',str(exe),str(fp),str(link['linked_text_file_offset']),str(link['text_bytes']),str(link['tree_symbol_offset']),'57'],b'READY exact guest caps\n','target_'+name)
 assert out==b'PASS rows=57 native_calls=57 full_loaded_text_equal=1 ABI=1\n'
 reports.append({'name':name,'export_name':export,'source_core_sha256':r['core_sha256'],'actual_text_sha256':sha(code),'object_sha256':sha(ob),'fixture_sha256':sha(fp.read_bytes()),'serializer':rec,'link':link,'target':run});print(name,'PASS',flush=True)
# Original bad byte packet controls with no target execution, alongside the
# historical raw frontend excluded inputs and actual planner invalid controls.
name=actual[0]['export_name'].encode();code=b''.join(struct.pack('<I',int(w,16)) for w in actual[0]['actual_words']);good=packet(name,code)
bad=[('magic',b'N'+good[1:]),('command',good[:8]+struct.pack('<Q',3)+good[16:]),('empty-name',packet(b'',code)),('name-cap',packet(b'a'*193,code)),('unaligned',packet(name,code+b'x')),('text-cap',packet(name,bytes(2468))),('reserved',good[:32]+struct.pack('<Q',1)+good[40:]),('truncated',good[:-1]),('trailing',good+b'\x00'),('name-bad',packet(b'9bad',code))]
refuses=[]
for name,raw in bad:_,rec=invoke('refuse_'+name,raw,None);refuses.append({'name':name,'receipt':rec})
assert source_guard(CORE)==identity and all(sha(k.read_bytes())==v for k,v in pins.items())
# Keep exact raw observed planner body, not only proof/status summaries.
(D/'planner.body.bin.gz').write_bytes(gzip.compress(body,mtime=0))
(D/'REPORT.json').write_text(json.dumps({'source_identity':identity,'historical_frontend_head':'8425eec9f2869aa432d49ae4d8c35878233c7765','historical_frontend_scope':historical,'planner_source_sha256':sha(planner_source),'planner_core_sha256':planner_core.sha256,'planner_object_sha256':native.sha256,'planner_fixture_sha256':sha(fixture.read_bytes()),'planner_body_sha256':sha(body),'planner_gate':pg,'planner_link':plink,'actual_planner_invalid_controls':neg,'actual_rows_and_machine_words':actual,'container_source_sha256':sha(source),'container_object_sha256':image.sha256,'container_DSO_sha256':sha(dso.read_bytes()),'actual_serialized_objects':reports,'actual_atomic_refusals':refuses,'actual_target_calls':len(reports)*57,'physical':False,'production':False},sort_keys=True,indent=2)+'\n')
