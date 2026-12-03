python3 - <<'PY'
import pathlib,json,os,time,subprocess,hashlib,stat,ctypes,signal
base=pathlib.Path('/home/qq/HeptaRuntimeTasks/hia-d10c-inner-edit-presentation-counterfactual-20261203-b1359-v1');base.mkdir(mode=0o700,exist_ok=False);tmp=base/'tmp';tmp.mkdir(mode=0o700)
original=pathlib.Path('/home/qq/HeptaRuntimeTasks/hia-d10c0-mcp-custody-20261203-b1359-v1');root=original/'source'
expected=json.loads((original/'SOURCE.json').read_text())
def unchanged():
 assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()=='d10c0bf86a84590871a2382ba9a2068aa6078030'
 for row in expected:
  p=root/row['path'];s=p.lstat();raw=p.read_bytes()
  assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and stat.S_IMODE(s.st_mode)==row['mode'] and len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256'],row['path']
 assert subprocess.check_output(['git','status','--porcelain=v1','--untracked-files=no'],cwd=root)==b''
unchanged()
script=r"""import pathlib,sys,json,hashlib,time,subprocess,traceback,shutil
base=pathlib.Path('/home/qq/HeptaRuntimeTasks/hia-d10c-inner-edit-presentation-counterfactual-20261203-b1359-v1')
original=pathlib.Path('/home/qq/HeptaRuntimeTasks/hia-d10c0-mcp-custody-20261203-b1359-v1');root=original/'source'
sys.path.insert(0,str(root))
from tools.hia_cold_compiler import read_cold_build_inputs
from tools import build_hia_core_static as static,build_hia_core_edit_link as link,build_hia_core_edit as core
inputs=read_cold_build_inputs(original/'fresh-cold.json');out=base/'build';out.mkdir(mode=0o700)
tools=static.cold_tools(out,inputs.compiler,original/'fresh-cold.json',inputs.sources)
original_presentation=core.NOMINAL_BUILD_SOURCES['public-presentation'];restored_presentation=core.NOMINAL_COMPONENTS['public-presentation']
assert original_presentation=='examples/hia_bootstrap/core_nominal_build_hash.hepta'
assert restored_presentation=='examples/hia_bootstrap/core_nominal_report_json.hepta'
assert original_presentation in inputs.sources and restored_presentation in inputs.sources
core.NOMINAL_BUILD_SOURCES['public-presentation']=restored_presentation
start=time.monotonic_ns();products=link.build_implementations(tools,inputs.sources,prover=None)
inner=base/'inner';inner.mkdir(mode=0o700);rows={}
for kind,(raw,details) in products.items():
 name=core.PROGRAMS[kind][0];path=inner/name;path.write_bytes(raw);path.chmod(0o500)
 rows[name]={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'elf64_header_hex':raw[:64].hex(),'details':details}
inputs.unchanged()
(base/'PRODUCTS.json').write_text(json.dumps({'source_head':'d10c0bf86a84590871a2382ba9a2068aa6078030','products':rows,'link_elapsed_ns':time.monotonic_ns()-start,'full_installation_claimed':False,'packed_launcher_used':False,'diagnostic_in_memory_mapping_override':{'from':original_presentation,'to':restored_presentation},'production_source_files_changed':False},indent=2,sort_keys=True)+'\n')
print(json.dumps({'inner_products':len(rows),'link_elapsed_ns':time.monotonic_ns()-start,'elf_bytes':{n:v['bytes'] for n,v in rows.items()}}),flush=True)
from tests.test_hia_core_edit_runtime import check_release,wire
try:
 comparisons=check_release(inner)
 result={'original_inner_edit_comparisons_passed':True,'comparisons':comparisons}
except BaseException as error:
 (base/'ORIGINAL-COMPARISON-FAILURE.txt').write_text(traceback.format_exc())
 result={'original_inner_edit_comparisons_passed':False,'error_type':type(error).__name__,'error':str(error)}
from tests.test_hia_edit_query import fixture
from tests.test_hia_edit_batch import selected
from hepta.hia_edit_query import prepare_edit,apply_edit
document=fixture();query=prepare_edit(document,**selected('y','op','calculate'));edit={'op':'int.sub.wrap'}
candidate,receipt=apply_edit(document,query,edit);expected=wire({**receipt,'program':candidate.as_dict()},pretty=True)
payload=wire([document,{'query':query,'response':edit}]);(base/'first-apply.stdin').write_bytes(payload);(base/'first-apply.expected').write_bytes(expected)
run=subprocess.run([inner/'hia-apply-edit'],input=payload,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={'PATH':''},timeout=20)
(base/'first-apply.stdout').write_bytes(run.stdout);(base/'first-apply.stderr').write_bytes(run.stderr)
result['first_apply']={'returncode':run.returncode,'exact_stdout':run.stdout==expected,'stdout_bytes':len(run.stdout),'stderr_bytes':len(run.stderr),'input_sha256':hashlib.sha256(payload).hexdigest(),'stdout_sha256':hashlib.sha256(run.stdout).hexdigest(),'expected_sha256':hashlib.sha256(expected).hexdigest()}
tracer=shutil.which('strace')
if tracer is not None:
 trace=subprocess.run([tracer,'-f','-qq','-s','160','-e','trace=read,write,mmap,mprotect,munmap,memfd_create,fcntl,execve,execveat,exit,exit_group','-o',str(base/'first-apply.strace'),str(inner/'hia-apply-edit')],input=payload,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={'PATH':''},timeout=20)
 result['trace_observation']={'returncode':trace.returncode,'same_stdout':trace.stdout==run.stdout,'stderr_bytes':len(trace.stderr),'traced':True}
else:result['trace_observation']={'traced':False,'reason':'strace unavailable'}
inputs.unchanged()
for name,row in rows.items():
 raw=(inner/name).read_bytes();assert len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256']
result.update(source_head='d10c0bf86a84590871a2382ba9a2068aa6078030',inner_ELF_only=True,full_installation_qualified=False,diagnostic_in_memory_mapping_override={'from':original_presentation,'to':restored_presentation},production_source_files_changed=False,original_full_core_build_unknown_job_retried=False)
(base/'DIAGNOSTIC.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps(result),flush=True)
raise SystemExit(0 if result['original_inner_edit_comparisons_passed'] else 1)
"""
p=base/'diagnose.py';p.write_text(script);p.chmod(0o400)
assert ctypes.CDLL(None,use_errno=True).prctl(36,1,0,0,0)==0
env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC','TMPDIR':str(tmp),'PYTHONDONTWRITEBYTECODE':'1'}
argv=['/home/qq/HeptaRuntimeTasks/hia-ee9841-source-repair-20261203-b1359-v1/venv/bin/python','-B',str(p)]
start=time.monotonic_ns();timed=False
with (base/'stdout.log').open('xb') as so,(base/'stderr.log').open('xb') as se:
 child=subprocess.Popen(argv,cwd=root,env=env,stdin=subprocess.DEVNULL,stdout=so,stderr=se,start_new_session=True)
 try:code=child.wait(timeout=180)
 except subprocess.TimeoutExpired:timed=True;code=None
end=time.monotonic_ns();echild=False;reaped=[];signalled=[];term=False
if timed:
 try:os.killpg(child.pid,signal.SIGTERM)
 except ProcessLookupError:pass
while time.monotonic_ns()-end<3000000000:
 if code is None:code=child.poll()
 try:
  pid,status=os.waitpid(-1,os.WNOHANG)
  if pid:reaped.append([pid,status]);continue
 except ChildProcessError:echild=True;break
 for token in pathlib.Path('/proc/self/task/'+str(os.getpid())+'/children').read_text().split():
  pid=int(token)
  try:
   fd=os.pidfd_open(pid)
   sig=signal.SIGKILL if time.monotonic_ns()-end>2500000000 else signal.SIGTERM
   signal.pidfd_send_signal(fd,sig);os.close(fd);signalled.append([pid,int(sig)])
  except ProcessLookupError:pass
 time.sleep(.005)
owner={'source_head':'d10c0bf86a84590871a2382ba9a2068aa6078030','returncode':code,'timed_out':timed,'elapsed_ns':end-start,'diagnostic_wall_limit_seconds':180,'cleanup_ns':time.monotonic_ns()-end,'cleanup_limit_seconds':3,'no_children_ECHILD':echild,'reaped':reaped,'signalled':signalled,'full_core_builder_retried':False,'diagnostic_in_memory_mapping_override':True,'source_unchanged':False}
unchanged();owner['source_unchanged']=True
owner['streams']={n:{'bytes':(base/(n+'.log')).stat().st_size,'sha256':hashlib.sha256((base/(n+'.log')).read_bytes()).hexdigest()} for n in ('stdout','stderr')}
(base/'OWNER.json').write_text(json.dumps(owner,indent=2,sort_keys=True)+'\n');print(json.dumps(owner),flush=True)
raise SystemExit(0 if code==0 and not timed and echild else 1)
PY
