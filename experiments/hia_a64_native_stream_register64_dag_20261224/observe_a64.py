"""Actual exact finite pure A64 planner and generated target observations under original caps."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")
from pathlib import Path
import hashlib,json,os,subprocess,sys,select,resource,shutil,time
D,ROOT=map(Path,sys.argv[1:3]);D=D.resolve();ROOT=ROOT.resolve();usr=ROOT/'usr';cross=usr/'aarch64-linux-gnu';lib=cross/'lib';gcc=usr/'bin/aarch64-linux-gnu-gcc-14';qemu=usr/'bin/qemu-aarch64'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
pins={gcc:'fb743ca27a77466c91da66047eec879a615993feaabd860aaf3750e7b222b131',usr/'bin/aarch64-linux-gnu-ld.bfd':'bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a',lib/'libc.a':'804402064b0766d3e379796ab1539081267fab63673f3585c21427a67867c812',usr/'lib/gcc-cross/aarch64-linux-gnu/14/libgcc.a':'60dbf748e1c310aa50300a33f30bf4ee070061071aee74a52cf115a7b8765e50',qemu:'73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943'}
assert all(sha(p)==v for p,v in pins.items())
gen=json.loads((D/'generation.json').read_bytes())
from custody import SOURCE_HEAD,SOURCE_TREE,SOURCE_SUPPORT
assert gen["source_identity"]=={"head":SOURCE_HEAD,"tree":SOURCE_TREE,"archive_files":7237,"source_files":3733,"support_sha256":SOURCE_SUPPORT}
assert gen['source_graphs']==226 and gen['accepted']+gen['pressure_refusals']==226
caps=[(resource.RLIMIT_CPU,10,'Max cpu time'),(resource.RLIMIT_AS,256<<20,'Max address space'),(resource.RLIMIT_STACK,8<<20,'Max stack size'),(resource.RLIMIT_FSIZE,16<<20,'Max file size'),(resource.RLIMIT_NOFILE,32,'Max open files'),(resource.RLIMIT_CORE,0,'Max core file size')]
def setup():
    for k,n,_ in caps:resource.setrlimit(k,(n,n))
def check_host(pid):
    lines=Path(f'/proc/{pid}/limits').read_text().splitlines();result={}
    for _,n,name in caps:
        row=next(x for x in lines if x.startswith(name));tail=row[len(name):].split();assert tail[0]==tail[1]==str(n),(name,tail);result[name]=[int(tail[0]),int(tail[1])]
    return result
def bounded_ready(p,deadline):
    expected=b'READY exact guest caps\n';data=b''
    while len(data)<len(expected):
        wait=deadline-time.monotonic()
        if wait<=0:break
        if not select.select([p.stdout],[],[],wait)[0]:break
        b=os.read(p.stdout.fileno(),1)
        if not b:break
        data+=b
        if not expected.startswith(data):break
    return data
def link(name,obj,objsha,anchor,define):
    assert sha(obj)==objsha
    exe=D/(name+'.observer');report=D/(name+'.link.json')
    cmd=[str(gcc),'--sysroot='+str(ROOT),'-B',str(cross/'bin')+'/','-B',str(usr/'lib/gcc-cross/aarch64-linux-gnu/14')+'/','-isystem',str(cross/'include'),'-L',str(lib),'-O2','-static','-Wall','-Wextra','-Werror','-Wl,-z,noexecstack,--no-relax',define,str(D/'observe.c'),str(D/'abi.S'),str(obj),'-o',str(exe)]
    z=subprocess.run(cmd,env=dict(os.environ,LD_LIBRARY_PATH=str(usr/'lib/x86_64-linux-gnu')),capture_output=True,check=True,timeout=30);assert not z.stdout and not z.stderr
    z=subprocess.run([sys.executable,'-B',str(D/'verify_link.py'),str(obj),str(exe),str(report),objsha,anchor],check=True,capture_output=True,timeout=15);assert not z.stderr
    r=json.loads(report.read_bytes());assert sha(exe)==r['linked_executable_sha256']
    return exe,r
def run(name,exe,link,fixture,fixture_sha,n):
    assert sha(fixture)==fixture_sha and sha(exe)==link['linked_executable_sha256'] and shutil.disk_usage(D).free>=int(3.5*(1<<30))
    command=[str(qemu),'-cpu','max',str(exe),str(fixture),str(link['linked_text_file_offset']),str(link['text_bytes']),str(link['tree_symbol_offset']),str(n)]
    env={k:v for k,v in os.environ.items() if not k.startswith(('QEMU_','LD_'))}
    start=time.monotonic();p=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,preexec_fn=setup)
    try:
        ready=bounded_ready(p,start+5);released=ready==b'READY exact guest caps\n'
        host=check_host(p.pid) if released else None
        stdout,stderr=p.communicate(b'Y' if released else b'',timeout=max(0.1,20-(time.monotonic()-start)))
    finally:
        if p.poll() is None:p.kill();p.wait(timeout=5)
    (D/(name+'.stdout')).write_bytes(ready+stdout);(D/(name+'.stderr')).write_bytes(stderr)
    assert p.returncode==0 and released and host is not None and not stderr,(name,p.returncode,stdout,stderr)
    assert stdout==f'PASS rows={n} native_calls={n} full_loaded_text_equal=1 ABI=1\n'.encode()
    assert sha(exe)==link['linked_executable_sha256'] and sha(fixture)==fixture_sha
    print(name,n,'PASS',flush=True)
    return {'subject':name,'actual_native_calls':n,'fixture_sha256':fixture_sha,'actual_host_caps':host,'guest_caps_exact_before_calls':True,'actual_stdout':(ready+stdout).decode(),'actual_exit':p.returncode,'static_link':link,'actual_emulated':True,'physical_execution':False}
reports=[];exe,r=link('planner',D/'planner.a64.o',gen['planner_a64_object_sha256'],'frontier','-DPLAN_MODE')
for x in gen['planner_batches']:
    reports.append(run(x['name'],exe,r,D/(x['name']+'.fixture'),x['fixture_sha256'],x['calls']))
planner_queries=sum(x['actual_native_calls'] for x in reports);assert planner_queries==gen['native_x64_planner_queries']
target=[]
for x in gen['modules']:
    name=x['name'];exe,r=link(name,D/(name+'.o'),x['object_sha256'],x['anchor'],f'-DSUBJECT_HEADER="{name}.h"')
    target.append(run(name,exe,r,D/(name+'.fixture'),x['fixture_sha256'],x['calls']))
assert sum(x['actual_native_calls'] for x in target)==gen['accepted']*57
assert all(sha(p)==v for p,v in pins.items())
(D/'A64_ACTUAL.json').write_text(json.dumps({'planner_reports':reports,'generated_target_reports':target,'tool_pins':{str(k.relative_to(ROOT)):v for k,v in pins.items()},'actual_planner_queries':planner_queries,'actual_generated_subject_ABI_calls':sum(x['actual_native_calls'] for x in target),'actual_guest_isa':'aarch64','physical_execution':False,'production':False},sort_keys=True,indent=2)+'\n')
