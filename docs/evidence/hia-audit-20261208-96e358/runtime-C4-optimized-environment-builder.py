import hashlib,importlib.metadata,json,os,pathlib,re,stat,subprocess,sys,tarfile,time,traceback
from pathlib import Path,PurePosixPath
base=Path('/home/qian-qi/hia-audit-96e358051fdd-runtime-campaign')
work=base/'python31214-pgo-lto-v1';work.mkdir(mode=0o700)
for name in ('downloads','source','build','tmp','logs'):(work/name).mkdir(mode=0o700)
prefix=work/'install';venv=work/'venv'
original_archive=base/'python31214-v3/downloads/Python-3.12.14.tar.xz'
archive=work/'downloads/Python-3.12.14.tar.xz'
expected_archive={'bytes':20820300,'sha256':'5c8462af5790baf43a321a1559dbe0db06d1be4300fb85fb53c40060668e548a'}
wheelhouse=base/'wheels-pypi'
wheel_pins={"attrs-26.1.0-py3-none-any.whl":{"bytes":67548,"sha256":"c647aa4a12dfbad9333ca4e71fe62ddc36f4e63b2d260a37a8b83d2f043ac309"},"jsonschema-4.26.0-py3-none-any.whl":{"bytes":90630,"sha256":"d489f15263b8d200f8387e64b4c3a75f06629559fb73deb8fdfb525f2dab50ce"},"jsonschema_specifications-2025.9.1-py3-none-any.whl":{"bytes":18437,"sha256":"98802fee3a11ee76ecaca44429fda8a41bff98b00a0f2838151b113f210cc6fe"},"packaging-26.4-py3-none-any.whl":{"bytes":140049,"sha256":"81383611a09c1bc0b08b76e0fd5829d7c6824c65b27a6aee339da133f4233ea2"},"referencing-0.37.0-py3-none-any.whl":{"bytes":26766,"sha256":"381329a9f99628c9069361716891d34ad94af76e461dcb0335825aecc7692231"},"rpds_py-2026.9.1-cp312-cp312-manylinux_2_17_x86_64.manylinux2014_x86_64.whl":{"bytes":371261,"sha256":"addeda51556dac7c1a2f14cda62db8b621cd12afba3091d03a96c72932387eab"},"setuptools-78.1.1-py3-none-any.whl":{"bytes":1256462,"sha256":"c3a9c4211ff4c309edb8b8c4f1cbfa7ae324c4ba9f91ff254e3d305b9fd54561"},"typing_extensions-4.16.0-py3-none-any.whl":{"bytes":45571,"sha256":"481caa481374e813c1b176ada14e97f1f67a4539ce9cfeb3f350d78d6370c2e8"},"wheel-0.46.3-py3-none-any.whl":{"bytes":30557,"sha256":"4b399d56c9d9338230118d705d9737a2a468ccca63d5e813e2a4fc7815d8bc4d"},"z3_solver-4.15.4.0-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl":{"bytes":29268352,"sha256":"7e103a6f203f505b8b8b8e5c931cc407c95b61556512d4921c1ddc0b3f41b08e"}}
dependencies={'z3-solver':'4.15.4.0','jsonschema':'4.26.0','setuptools':'78.1.1','wheel':'0.46.3'}
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def stamp(x):return [x.st_dev,x.st_ino,x.st_mode,x.st_nlink,x.st_size,x.st_mtime_ns,x.st_ctime_ns]
def read(path):
 first=path.lstat();fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
 with os.fdopen(fd,'rb') as stream:
  a=os.fstat(stream.fileno())
  if not stat.S_ISREG(a.st_mode) or a.st_nlink!=1 or stamp(a)!=stamp(first):raise ValueError('independent regular file required: '+str(path))
  raw=stream.read(a.st_size+1);b=os.fstat(stream.fileno())
 if len(raw)!=a.st_size or stamp(a)!=stamp(b) or stamp(a)!=stamp(path.lstat()):raise ValueError('source changed while reading: '+str(path))
 return raw
def observation(path):
 raw=read(path);return {**pin(raw),'physical':stamp(path.lstat())}
report={'schema':'hia.audit.private-python31214-optimized-preparation.v1','status':'PREPARING','requested_version':'3.12.14','changes':['new private CPython3.12.14 build with standard --enable-optimizations and --with-lto','new private install prefix and venv; same exact original wheel artifacts'],'production_interpreters_or_services_modified':False,'old_environment_replaced':False,'C4_sources_modified':False,'C4_gate_executed':False,'commands':[],'dependencies':dependencies,'official_source':{'url':'https://www.python.org/ftp/python/3.12.14/Python-3.12.14.tar.xz','release_page':'https://www.python.org/downloads/release/python-31214/',**expected_archive},'original_preparation':{'bytes':8038,'sha256':'715087c71a77c1a3812e983a990678fec8f6b71bccad83d12314f7a7135d7ffd'},'build_resource_request':{'cpu_quota_percent':600,'memory_max_bytes':8589934592,'outer_timeout_seconds':3600},'started_ns':time.time_ns()}
def save():(work/'PREPARATION.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
owner_path=base/'runtime_workflow_owner_v2.py';owner_raw=read(owner_path)
if pin(owner_raw)!={'bytes':7896,'sha256':'62f703626faf526b1c8adf642b6706318343e0734f2d28b74659c21f582a3f3f'}:raise ValueError('reviewed owner changed')
ns={'__name__':'python_build_reviewed_owner','__file__':str(owner_path)};exec(compile(owner_raw,str(owner_path),'exec',dont_inherit=True),ns)
env=dict(os.environ)
for name in ('PYTHONPATH','PYTHONHOME','PYTHONSTARTUP','VIRTUAL_ENV','CONDA_PREFIX','LD_PRELOAD','CFLAGS','CPPFLAGS','LDFLAGS','CC','CXX','CONFIG_SITE','MAKEFLAGS','MFLAGS','PROFILE_TASK'):env.pop(name,None)
env.update(PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',TMPDIR=str(work/'tmp'),CONFIG_SITE='/dev/null',CC='/usr/bin/gcc',CXX='/usr/bin/g++',PIP_CONFIG_FILE='/dev/null',PIP_DISABLE_PIP_VERSION_CHECK='1',PATH='/usr/bin:/bin')
owner=ns['WorkflowProcessOwner']();captured={};global_deadline=time.monotonic()+3480
def run(label,args,*,cwd=work,seconds=300):
 row={'label':label,'args':list(map(str,args)),'cwd':str(cwd),'requested_step_seconds':seconds,'started_ns':time.time_ns()}
 report['commands'].append(row);report['active']=label;save();started=time.monotonic()
 try:
  with (work/'logs'/(label+'.log')).open('xb') as stream:ns['run_owned_workflow_step'](owner,row['args'],cwd=cwd,env=env,stdout=stream,stderr=subprocess.STDOUT,deadline=min(global_deadline,started+seconds),row=row)
  if row.get('exit_code')!=0:raise ValueError(label+' exited '+str(row.get('exit_code')))
  if row['process_ownership']['live_children_killed']:raise ValueError(label+' left a live child after return')
 finally:
  row['wall_seconds']=time.monotonic()-started;row['completed_ns']=time.time_ns();row['log']=observation(work/'logs'/(label+'.log'));report.pop('active',None);save()
 return read(work/'logs'/(label+'.log'))
save()
try:
 original_report=base/'python31214-v3/PREPARATION.json'
 if pin(read(original_report))!=report['original_preparation']:raise ValueError('previous exact interpreter evidence changed')
 old_python=base/'python31214-v3/install/bin/python3.12'
 if pin(read(old_python))!={'bytes':31894896,'sha256':'d7f690b52aa0dd8d5da387185160cf34dfef6a9b168dee389a55beb7610dfca3'}:raise ValueError('previous interpreter image changed')
 captured['previous_interpreter']=(old_python,observation(old_python));captured['source_archive']=(original_archive,observation(original_archive));captured['previous_preparation']=(original_report,observation(original_report))
 if {k:captured['source_archive'][1][k] for k in ('bytes','sha256')}!=expected_archive:raise ValueError('fixed complete official archive changed')
 if {p.name for p in wheelhouse.glob('*.whl')}!=set(wheel_pins):raise ValueError('original complete wheel inventory changed')
 for name,expected in wheel_pins.items():
  path=wheelhouse/name;actual=observation(path)
  if {k:actual[k] for k in ('bytes','sha256')}!=expected:raise ValueError('original wheel bytes changed: '+name)
  captured['wheel:'+name]=(path,actual)
 with archive.open('xb') as stream:stream.write(read(original_archive))
 if pin(read(archive))!=expected_archive:raise ValueError('independent official archive copy differs')
 report['original_inputs']={k:{'path':str(p),**row} for k,(p,row) in captured.items()};save()
 members=set()
 with tarfile.open(archive,'r:xz') as source_tar:
  for member in source_tar:
   name=PurePosixPath(member.name)
   if name.is_absolute() or not name.parts or name.parts[0]!='Python-3.12.14' or any(x in ('','..','.') for x in name.parts) or member.name in members:raise ValueError('noncanonical duplicate archive member')
   members.add(member.name);dest=work/'source'/Path(*name.parts)
   if member.isdir():dest.mkdir(parents=True,exist_ok=True);dest.chmod(0o755)
   elif member.isfile():
    dest.parent.mkdir(parents=True,exist_ok=True)
    with source_tar.extractfile(member) as inp,dest.open('xb') as dst:
     remaining=member.size
     while remaining:
      data=inp.read(min(1<<20,remaining))
      if not data:raise ValueError('truncated official source member')
      dst.write(data);remaining-=len(data)
    dest.chmod(0o755 if member.mode&0o111 else 0o644);os.utime(dest,(member.mtime,member.mtime))
   else:raise ValueError('non-regular official source archive member')
 if len(members)!=4934:raise ValueError('official source archive member domain changed')
 report['official_source']['archive_members']=len(members)
 run('gcc-version',['/usr/bin/gcc','--version'],seconds=30)
 run('ld-version',['/usr/bin/ld','--version'],seconds=30)
 run('make-version',['/usr/bin/make','--version'],seconds=30)
 configure=work/'source/Python-3.12.14/configure'
 run('configure',[configure,'--prefix='+str(prefix),'--with-ensurepip=install','--enable-optimizations','--with-lto'],cwd=work/'build',seconds=300)
 makefile=read(work/'build/Makefile').decode()
 if re.search(r'^prefix\s*=\s*'+re.escape(str(prefix))+r'\s*$',makefile,re.M) is None:raise ValueError('install prefix is not task-private')
 report['configured_makefile']=pin(makefile.encode());report['standard_profile_task']=[x for x in makefile.splitlines() if x.startswith('PROFILE_TASK')];save()
 run('build-standard-profile-opt',['/usr/bin/make','-j6','profile-opt'],cwd=work/'build',seconds=2400)
 run('altinstall',['/usr/bin/make','-j6','altinstall'],cwd=work/'build',seconds=600)
 python=prefix/'bin/python3.12'
 run('venv',[python,'-I','-B','-m','venv',venv],seconds=120)
 py=venv/'bin/python'
 run('dependencies',[py,'-I','-B','-m','pip','--isolated','install','--no-cache-dir','--no-index','--find-links',wheelhouse,*[n+'=='+v for n,v in dependencies.items()]],seconds=180)
 run('pip-check',[py,'-I','-B','-m','pip','--isolated','check'],seconds=60)
 query="import importlib.metadata,json,ssl,sys,sysconfig,zlib,bz2,lzma,sqlite3,ctypes,jsonschema,z3; expected="+repr(dependencies)+"; assert sys.version_info[:3]==(3,12,14); observed={n:importlib.metadata.version(n) for n in expected}; assert observed==expected; assert z3.get_version()==(4,15,4,0); assert sysconfig.get_config_var('Py_DEBUG')==0; cfg=sysconfig.get_config_var('CONFIG_ARGS'); flags=sysconfig.get_config_var('PY_CFLAGS_NODIST'); assert '--enable-optimizations' in cfg and '--with-lto' in cfg and '-fprofile-use' in flags and '-flto' in flags; x=z3.Int('x'); s=z3.Solver(); s.add(x>0,x<0); assert s.check()==z3.unsat; jsonschema.validate({'count':1},{'type':'object','properties':{'count':{'type':'integer'}},'required':['count']}); print(json.dumps({'version':sys.version,'version_info':list(sys.version_info[:3]),'executable':sys.executable,'prefix':sys.prefix,'base_prefix':sys.base_prefix,'dependencies':observed,'z3':z3.get_version_string(),'ssl':ssl.OPENSSL_VERSION,'isolated':sys.flags.isolated,'bytecode_disabled':sys.dont_write_bytecode,'config':{k:sysconfig.get_config_var(k) for k in ('CONFIG_ARGS','Py_DEBUG','CFLAGS','PY_CFLAGS','PY_CFLAGS_NODIST','PGO_PROF_USE_FLAG','PROFILE_TASK')}},sort_keys=True))"
 raw=run('isolated-actual-environment',[py,'-I','-B','-c',query],seconds=60)
 report['actual_environment']=json.loads(raw);report['interpreter']={'path':str(python),**observation(python)}
 report['status']='READY'
except BaseException as error:
 report['status']='FAILED';report['error']={'type':type(error).__name__,'message':str(error),'traceback':traceback.format_exc()}
finally:
 report['process_cleanup_before_source_reread']=owner.finish()
 try:
  for name,(path,expected) in captured.items():
   if observation(path)!=expected:raise ValueError('original preparation input changed: '+name)
  if read(owner_path)!=owner_raw:raise ValueError('reviewed process owner changed')
  report['original_source_archive_wheels_interpreter_and_preparation_unchanged']=True
 except BaseException as error:
  report['status']='FAILED';report['terminal_input_error']={'type':type(error).__name__,'message':str(error)}
 report['terminal_process_ownership']=owner.finish()
 for key in ('process_cleanup_before_source_reread','terminal_process_ownership'):
  if not report[key]['complete'] or report[key]['live_children_killed']:report['status']='FAILED'
 report['completed_ns']=time.time_ns();save()
print(json.dumps({'status':report['status'],'report':str(work/'PREPARATION.json'),'pin':pin(read(work/'PREPARATION.json')),'actual_environment':report.get('actual_environment'),'error':report.get('error')},sort_keys=True),flush=True)
raise SystemExit(0 if report['status']=='READY' else 1)
