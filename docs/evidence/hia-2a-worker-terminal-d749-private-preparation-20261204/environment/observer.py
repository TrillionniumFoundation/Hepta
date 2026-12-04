"""Read current interpreter/dependency facts after the retained SSH preflight."""
from pathlib import Path
from hashlib import sha256
import importlib.metadata, json, os, signal, stat, subprocess, sys, time, traceback
ROOT=Path('/home/qq/HeptaRuntimeTasks/hia-current-d749-2a-environment-read-20261204-b1359-v1')
OLD=Path('/home/qq/HeptaRuntimeTasks/hia-current-d749-2a-samehost-preflight-20261204-b1359-v1')
os.umask(0o077);ROOT.mkdir(mode=0o700)
start=time.monotonic_ns()
report={'schema':'hepta.hia.d749-2a-environment-read.v1','metadata_read_complete':False,
'original_ssh_probe_job':'1a2409c33b8-e37d-9023','original_ssh_probe_whole_failed_preserved':True,
'ssh_commands':0,'native_or_business_calls':0,'packages_installed':False,'global_files_modified':False,
'original_worker_gate_unchanged':True,'common_campaign_environment_admitted':False}
def stamp(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def pin(b):return {'bytes':len(b),'sha256':sha256(b).hexdigest()}
def read(p,limit):
 p=Path(p);assert p.parent.resolve(strict=True)==p.parent
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:
  a=os.fstat(fd);assert stat.S_ISREG(a.st_mode) and 0<=a.st_size<=limit and a.st_nlink>=1
  parts=[]
  while b:=os.read(fd,1048576):parts.append(b)
  b=b''.join(parts);assert len(b)==a.st_size and stamp(a)==stamp(os.fstat(fd))==stamp(p.lstat())
  return b,stamp(a)
 finally:os.close(fd)
def write(p,b):
 with p.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
 assert read(p,len(b))[0]==b
try:
 old,old_st=read(OLD/'REPORT.json',65536)
 assert pin(old)=={'bytes':5213,'sha256':'e6b20dde5b46dc00958f7f9d24de994329e18d65f1218993e8bcaedc278cbb7d'}
 v=json.loads(old)
 assert v['passed'] is False and v['ssh_result']['exit_code']==0 and v['same_nonce_bytes_physical_uid_gid_boot'] is True and v['existing_keys_trust_config_metadata_unchanged'] is True
 old_stdout,old_stdout_st=read(OLD/'ssh.stdout',65536);old_stderr,old_stderr_st=read(OLD/'ssh.stderr',65536)
 assert pin(old_stdout)==v['ssh_result']['stdout'] and pin(old_stderr)==v['ssh_result']['stderr'] and old_stderr==b''
 assert json.loads(old_stdout)==v['same_host_identity']
 nonce,nonce_st=read(OLD/'nonce.bin',64)
 assert nonce.hex()==v['same_host_identity']['nonce_hex'] and pin(nonce)==v['same_host_identity']['nonce'] and nonce_st==v['same_host_identity']['physical']
 report['retained_ssh_only_observation']={'report':pin(old),'stdout':pin(old_stdout),'stderr':pin(old_stderr),'same_host_identity':v['same_host_identity'],'whole_report_passed':False,'ssh_not_repeated':True}
 image=Path('/proc/self/exe').resolve(strict=True)
 expected_path=Path('/usr/bin/python3').resolve(strict=True)
 assert image==expected_path
 raw,image_st=read(image,64<<20)
 assert image_st[3]==0 and stat.S_IMODE(image_st[2])==0o755
 assert pin(raw)=={'bytes':7477160,'sha256':'52e0a13e60a981d8c4b6478be2ba5176f69da07948a056bf49cf6f077e30cb41'}
 report['actual_python']={'requested':'/usr/bin/python3','executable':sys.executable,'resolved_path':str(image),'version':sys.version,'prefix':sys.prefix,'base_prefix':sys.base_prefix,'image':pin(raw),'physical':image_st,'stable_during_read':True}
 report['previous_worker_environment_comparison']={'same_bytes':True,'previous_nlink':1,'current_nlink':image_st[5],'previous_ctime_ns':1791031877815904042,'current_ctime_ns':image_st[8],'old_physical_guard_satisfied':image_st[5]==1 and image_st[8]==1791031877815904042}
 expected={'z3-solver':'4.15.4.0','jsonschema':'4.26.0','setuptools':'78.1.1','wheel':'0.46.3'}
 packages={}
 for name,version in expected.items():
  try:
   d=importlib.metadata.distribution(name)
   packages[name]={'expected':version,'actual':d.version,'location':str(d.locate_file('')),'exact_version':d.version==version}
  except importlib.metadata.PackageNotFoundError:packages[name]={'expected':version,'present':False,'exact_version':False}
 report['distributions']=packages;report['required_distribution_versions_present']=all(x['exact_version'] for x in packages.values())
 args=[sys.executable,'-I','-B','-m','pip','--version']
 with (ROOT/'pip-version.stdout').open('xb') as out,(ROOT/'pip-version.stderr').open('xb') as err:
  child=subprocess.Popen(args,cwd=ROOT,env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','PYTHONDONTWRITEBYTECODE':'1','PIP_DISABLE_PIP_VERSION_CHECK':'1'},stdout=out,stderr=err,start_new_session=True)
  try:code=child.wait(timeout=10)
  except subprocess.TimeoutExpired:
   os.killpg(child.pid,signal.SIGTERM)
   try:child.wait(timeout=3)
   except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait()
   raise
 out,os1=read(ROOT/'pip-version.stdout',65536);err,es1=read(ROOT/'pip-version.stderr',65536)
 report['pip']={'argv':args,'returncode':code,'stdout':pin(out),'stderr':pin(err),'text':out.decode(errors='replace'),'error_text':err.decode(errors='replace')}
 report['actual_pip_command_available']=code==0
 paths=['/usr/bin/python3.12','/usr/bin/python3.12.14','/usr/local/bin/python3.12','/home/qq/.local/bin/python3.12','/opt/hostedtoolcache/Python/3.12.14/x64/bin/python','/home/qq/.local/share/uv/python/cpython-3.12.14-linux-x86_64-gnu/bin/python3.12']
 report['fixed_alternate_paths']={}
 for name in paths:
  p=Path(name);row={'exists':p.exists()}
  if row['exists']:row.update(resolved=str(p.resolve(strict=True)),physical=stamp(p.stat()))
  report['fixed_alternate_paths'][name]=row
 assert read(OLD/'REPORT.json',65536)==(old,old_st)
 assert read(OLD/'ssh.stdout',65536)==(old_stdout,old_stdout_st)
 assert read(OLD/'ssh.stderr',65536)==(old_stderr,old_stderr_st)
 assert read(OLD/'nonce.bin',64)==(nonce,nonce_st)
 assert read(image,64<<20)==(raw,image_st)
 try:os.waitpid(-1,os.WNOHANG);raise AssertionError('child remains')
 except ChildProcessError:report['cleanup']={'complete':True,'terminal':'ECHILD'}
 report['metadata_read_complete']=True
except BaseException:report['error']=traceback.format_exc()
finally:
 report['elapsed_ns']=time.monotonic_ns()-start
 b=json.dumps(report,sort_keys=True,indent=2).encode()+b'\n';write(ROOT/'REPORT.json',b)
 print(json.dumps({'metadata_read_complete':report['metadata_read_complete'],'report':pin(b),'dependencies_exact':report.get('required_distribution_versions_present'),'pip_available':report.get('actual_pip_command_available'),'elapsed_ns':report['elapsed_ns']},sort_keys=True),flush=True)
if not report['metadata_read_complete']:raise SystemExit(1)
