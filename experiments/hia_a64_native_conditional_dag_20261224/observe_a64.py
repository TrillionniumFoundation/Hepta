from pathlib import Path
import hashlib,json,os,subprocess,sys,selectors,resource,shutil
D,ROOT=map(Path,sys.argv[1:3]);D=D.resolve();ROOT=ROOT.resolve();usr=ROOT/'usr';cross=usr/'aarch64-linux-gnu';lib=cross/'lib';gcc=usr/'bin/aarch64-linux-gnu-gcc-14';qemu=usr/'bin/qemu-aarch64'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
pins={gcc:'fb743ca27a77466c91da66047eec879a615993feaabd860aaf3750e7b222b131',usr/'bin/aarch64-linux-gnu-ld.bfd':'bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a',lib/'libc.a':'804402064b0766d3e379796ab1539081267fab63673f3585c21427a67867c812',usr/'lib/gcc-cross/aarch64-linux-gnu/14/libgcc.a':'60dbf748e1c310aa50300a33f30bf4ee070061071aee74a52cf115a7b8765e50',qemu:'73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943'}
assert all(sha(p)==v for p,v in pins.items())
gen=json.loads((D/'generation.json').read_bytes());rows=[{'name':'planner','object':'planner.a64.o','fixture':'planner.fixture','fixture_sha256':gen['planner_fixture_sha256'],'object_sha256':gen['planner_a64_object_sha256'],'calls':gen['actual_x64_native_planner_queries'],'anchor':'plan_word','define':'-DPLAN_MODE'}]
for m in gen['modules']:
 start=m['start'];rows.append(dict(m,name='dag_module_'+str(start),object=f'dag_module_{start}.o',fixture=f'dag_module_{start}.fixture',define=f'-DSUBJECT_HEADER="dag_module_{start}.h"'))
caps=[(resource.RLIMIT_CPU,10,'Max cpu time'),(resource.RLIMIT_AS,256<<20,'Max address space'),(resource.RLIMIT_STACK,8<<20,'Max stack size'),(resource.RLIMIT_FSIZE,16<<20,'Max file size'),(resource.RLIMIT_NOFILE,32,'Max open files'),(resource.RLIMIT_CORE,0,'Max core file size')]
def setup():
 for k,n,_ in caps:resource.setrlimit(k,(n,n))
def check_host(pid):
 lines=Path(f'/proc/{pid}/limits').read_text().splitlines();result={}
 for _,n,name in caps:
  row=next(x for x in lines if x.startswith(name));tail=row[len(name):].split();assert tail[0]==tail[1]==str(n),(name,tail);result[name]=[int(tail[0]),int(tail[1])]
 return result
reports=[]
for r in rows:
 assert shutil.disk_usage(D).free>=int(3.5*(1<<30))
 subject=r['name'];obj=D/r['object'];exe=D/(subject+'.observer');fixture=D/r['fixture'];linkfile=D/(subject+'.link.json');n=r['calls']
 assert sha(obj)==r['object_sha256'] and sha(fixture)==r['fixture_sha256']
 cmd=[str(gcc),'--sysroot='+str(ROOT),'-B',str(cross/'bin')+'/','-B',str(usr/'lib/gcc-cross/aarch64-linux-gnu/14')+'/','-isystem',str(cross/'include'),'-L',str(lib),'-O2','-static','-Wall','-Wextra','-Werror','-Wl,-z,noexecstack,--no-relax',r['define'],str(D/'observe.c'),str(D/'abi.S'),str(obj),'-o',str(exe)]
 result=subprocess.run(cmd,env=dict(os.environ,LD_LIBRARY_PATH=str(usr/'lib/x86_64-linux-gnu')),capture_output=True,check=True,timeout=30);assert not result.stdout and not result.stderr
 subprocess.run([sys.executable,str(D/'verify_link.py'),str(obj),str(exe),str(linkfile),sha(obj),r['anchor']],check=True,capture_output=True,timeout=15)
 link=json.loads(linkfile.read_bytes());assert sha(exe)==link['linked_executable_sha256']
 command=[str(qemu),'-cpu','max',str(exe),str(fixture),str(link['linked_text_file_offset']),str(link['text_bytes']),str(link['tree_symbol_offset']),str(n)]
 env={k:v for k,v in os.environ.items() if not k.startswith(('QEMU_','LD_'))}
 p=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,preexec_fn=setup)
 try:
  sel=selectors.DefaultSelector();sel.register(p.stdout,selectors.EVENT_READ);assert sel.select(20),'guest readiness timeout'
  ready=p.stdout.readline();assert ready==b'READY exact guest caps\n',ready;observed=check_host(p.pid)
  stdout,stderr=p.communicate(b'Y',timeout=20);assert p.returncode==0 and not stderr,(subject,p.returncode,stdout,stderr)
  assert stdout==f'PASS rows={n} native_calls={n} full_loaded_text_equal=1 ABI=1\n'.encode(),stdout
 finally:
  if p.poll() is None:p.kill();p.wait(timeout=5)
 assert sha(exe)==link['linked_executable_sha256']
 reports.append({'subject':subject,'actual_native_calls':n,'fixture_sha256':sha(fixture),'actual_host_caps':observed,'guest_caps_exact_before_calls':True,'actual_stdout':(ready+stdout).decode(),'actual_exit':p.returncode,'static_link':link,'actual_emulated':True,'physical_execution':False})
 print(subject,n,'PASS',flush=True)
(D/'A64_ACTUAL.json').write_text(json.dumps({'reports':reports,'tool_pins':{str(k.relative_to(ROOT)):v for k,v in pins.items()},'total_actual_planner_queries':reports[0]['actual_native_calls'],'total_actual_generated_subject_ABI_calls':sum(r['actual_native_calls'] for r in reports[1:]),'actual_guest_isa':'aarch64','physical_execution':False},sort_keys=True,indent=2)+'\n')
