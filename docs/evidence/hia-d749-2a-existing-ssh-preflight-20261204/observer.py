"""Read an existing strict SSH alias for the new d749/2a candidate only."""
from pathlib import Path
from hashlib import sha256
import json, os, secrets, signal, stat, subprocess, sys, time, traceback, shlex
ROOT=Path('/home/qq/HeptaRuntimeTasks/hia-current-d749-2a-samehost-preflight-20261204-b1359-v1')
ALIAS='hia-common-ai395-loopback-v1'
CONFIG=Path('/home/qq/.ssh/config')
KEY=Path('/home/qq/HeptaRuntimeTasks/hia-common-ai395-loopback-ssh-20261203-2c4ada-v1/identity')
KNOWN=KEY.with_name('known_hosts')
HEAD='2a03549ad6e9a6bf616a182b3888d10bdb2e134b'
TREE='b18e30cf14f211b24b94ae4122ca40c3ac5132d8'
RUNTIME='d7498afe6257cdd4f70a0eaf382f8f442e77d526'
RTREE='c8adf235f449e7dee1be086ab6abdc12c145c117'
SOURCE=Path('/home/qq/HeptaRuntimeTasks/hia-worker-sha-final-2a-20261204-b1359-v1/hepta')
OLD_RUNTIME=Path('/home/qq/HeptaRuntimeTasks/hia-runtime-source-lan-origin-20261203-b1359-v1/runtime')
os.umask(0o077)
ROOT.mkdir(mode=0o700)
start=time.monotonic_ns()
report={'schema':'hepta.hia.d749-2a-existing-samehost-ssh-preflight.v1','passed':False,
'intended_sources':{'hepta':{'commit':HEAD,'tree':TREE},'runtime':{'commit':RUNTIME,'tree':RTREE}},
'alias':ALIAS,'existing_config':str(CONFIG),'original_unknown_job_preserved':'1a23ca2644c-e37d-5b18',
'new_candidate_probe_not_original_job_replay':True,'ssh_read_only':True,'credentials_created_or_copied':False,
'keys_trust_daemons_modified':False,'product_or_business_calls':0,'native_or_rust_qualified':False,
'new_namespace':str(ROOT),'ssh_timeout_seconds':15,'cleanup_seconds':3}
def pin(b):return {'bytes':len(b),'sha256':sha256(b).hexdigest()}
def stamp(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def read(p):
 p=Path(p);assert p.parent.resolve(strict=True)==p.parent
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:
  before=os.fstat(fd);assert stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_size<=65536
  b=b''
  while q:=os.read(fd,65536):b+=q
  assert stamp(before)==stamp(os.fstat(fd))==stamp(p.lstat()) and len(b)==before.st_size
  return b,stamp(before)
 finally:os.close(fd)
def write(p,b,mode=0o400):
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode)
 try:os.write(fd,b);os.fsync(fd)
 finally:os.close(fd)
 assert read(p)[0]==b
def save():
 b=json.dumps(report,sort_keys=True,indent=2).encode()+b'\n'
 (ROOT/'REPORT.json').write_bytes(b)
def source_identity(p):
 env={'PATH':'/usr/bin:/bin','LANG':'C','LC_ALL':'C','GIT_OPTIONAL_LOCKS':'0','GIT_NO_LAZY_FETCH':'1'}
 if not p.is_dir():return {'path':str(p),'exists':False,'whole_checkout_admitted':False}
 r={'path':str(p),'exists':True,'whole_checkout_admitted':False}
 for field,args in [('commit',['rev-parse','HEAD']),('tree',['rev-parse','HEAD^{tree}'])]:
  q=subprocess.run(['/usr/bin/git','--no-replace-objects','-C',str(p),*args],env=env,capture_output=True,timeout=5)
  r[field+'_command']={'returncode':q.returncode,'stdout':pin(q.stdout),'stderr':pin(q.stderr)}
  if q.returncode!=0:raise RuntimeError('existing source Git identity failed')
  r[field]=q.stdout.decode().strip()
 return r
try:
 config_raw,config_st=read(CONFIG)
 assert pin(config_raw)=={'bytes':701,'sha256':'4e8b303659a3f5b8431f39782e9e94eda53ec7afa7e2c56879cf0fdb142b179c'}
 assert stat.S_IMODE(config_st[2])==0o600 and config_st[3]==os.geteuid()
 assert ('Host '+ALIAS+'\n').encode() in config_raw
 # Never open or hash the private key; the existing SSH client alone consumes it.
 assert KEY.parent.resolve(strict=True)==KEY.parent
 key_st=stamp(KEY.lstat());assert stat.S_ISREG(key_st[2]) and not stat.S_ISLNK(key_st[2]) and key_st[5]==1 and key_st[3]==os.geteuid()
 assert stat.S_IMODE(key_st[2]) in (0o400,0o600)
 known_raw,known_st=read(KNOWN)
 assert known_st[3]==os.geteuid() and stat.S_IMODE(known_st[2])&0o022==0
 report['existing_ssh_inputs']={'config':{**pin(config_raw),'physical':config_st},
   'private_identity_metadata_only':{'path':str(KEY),'physical':key_st,'file_content_read':False},
   'known_hosts':{**pin(known_raw),'physical':known_st}}
 nonce=secrets.token_bytes(48);nonce_path=ROOT/'nonce.bin';write(nonce_path,nonce)
 nonce_raw,nonce_st=read(nonce_path);assert nonce_raw==nonce
 local={'uid':os.geteuid(),'gid':os.getegid(),'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
        'nonce_hex':nonce.hex(),'nonce':pin(nonce),'physical':nonce_st}
 remote_code="""from pathlib import Path
from hashlib import sha256
import os,stat,json,sys
p=Path(sys.argv[1])
assert p.parent.resolve(strict=True)==p.parent
fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
def stamp(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
try:
 s=os.fstat(fd)
 assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==os.geteuid() and s.st_size==48 and stat.S_IMODE(s.st_mode)==0o400
 raw=os.read(fd,49)
 assert len(raw)==48 and os.read(fd,1)==b''
 assert stamp(s)==stamp(os.fstat(fd))==stamp(p.lstat())
 print(json.dumps({'uid':os.geteuid(),'gid':os.getegid(),'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'nonce_hex':raw.hex(),'nonce':{'bytes':len(raw),'sha256':sha256(raw).hexdigest()},'physical':stamp(s)},sort_keys=True))
finally:os.close(fd)
"""
 args=['/usr/bin/ssh','-T','-oBatchMode=yes','-oStrictHostKeyChecking=yes','-oUpdateHostKeys=no',
       '-oIdentitiesOnly=yes','-oForwardAgent=no','-oClearAllForwardings=yes','-oControlMaster=no',
       '-oControlPath=none','-oConnectTimeout=5',ALIAS,
       shlex.join(['/usr/bin/python3','-I','-B','-c',remote_code,str(nonce_path)])]
 write(ROOT/'ssh-command.json',json.dumps({'argv':args,'timeout_seconds':15,'local_expected':local},sort_keys=True,indent=2).encode()+b'\n')
 before=time.monotonic_ns()
 child=subprocess.Popen(args,cwd=ROOT,env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8'},stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
 try:out,err=child.communicate(timeout=15)
 except subprocess.TimeoutExpired:
  report['ssh_timed_out']=True
  os.killpg(child.pid,signal.SIGTERM)
  try:out,err=child.communicate(timeout=3)
  except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);out,err=child.communicate()
  write(ROOT/'ssh.stdout',out);write(ROOT/'ssh.stderr',err)
  raise
 write(ROOT/'ssh.stdout',out);write(ROOT/'ssh.stderr',err)
 report['ssh_result']={'exit_code':child.returncode,'elapsed_ns':time.monotonic_ns()-before,'stdout':pin(out),'stderr':pin(err)}
 assert child.returncode==0 and err==b''
 remote=json.loads(out)
 assert remote==local
 assert read(nonce_path)==(nonce_raw,nonce_st) and Path('/proc/sys/kernel/random/boot_id').read_text().strip()==local['boot_id']
 assert read(CONFIG)==(config_raw,config_st) and read(KNOWN)==(known_raw,known_st)
 assert stamp(KEY.lstat())==key_st
 report['same_host_identity']=local
 report['same_nonce_bytes_physical_uid_gid_boot']=True
 report['existing_keys_trust_config_metadata_unchanged']=True
 source=source_identity(SOURCE);assert source['commit']==HEAD and source['tree']==TREE
 report['hepta_source_identity']=source
 report['known_runtime_cache_identity']=source_identity(OLD_RUNTIME)
 import importlib.metadata, importlib.util
 expected={'z3-solver':'4.15.4.0','jsonschema':'4.26.0','setuptools':'78.1.1','wheel':'0.46.3'}
 packages={}
 for name,version in expected.items():
  try:
   dist=importlib.metadata.distribution(name)
   packages[name]={'expected':version,'actual':dist.version,'location':str(dist.locate_file('')),'exact_version':dist.version==version}
  except importlib.metadata.PackageNotFoundError:packages[name]={'expected':version,'present':False,'exact_version':False}
 image=Path('/proc/self/exe').resolve(strict=True);fd=os.open(image,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:
  image_before=os.fstat(fd);digest=sha256();size=0
  assert stat.S_ISREG(image_before.st_mode) and image_before.st_uid==0 and image_before.st_nlink==1
  while part:=os.read(fd,1048576):digest.update(part);size+=len(part)
  assert stamp(image_before)==stamp(os.fstat(fd))==stamp(image.lstat())
 finally:os.close(fd)
 pip_args=[sys.executable,'-I','-B','-m','pip','--version']
 pip=subprocess.run(pip_args,cwd=ROOT,env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','PYTHONDONTWRITEBYTECODE':'1','PIP_DISABLE_PIP_VERSION_CHECK':'1'},capture_output=True,timeout=10)
 write(ROOT/'pip-version.stdout',pip.stdout);write(ROOT/'pip-version.stderr',pip.stderr)
 report['actual_observer_environment']={'executable':sys.executable,'version':sys.version,'image':{'path':str(image),'bytes':size,'sha256':digest.hexdigest(),'physical':stamp(image_before)},'pip':{'argv':pip_args,'returncode':pip.returncode,'stdout':pin(pip.stdout),'stderr':pin(pip.stderr)},'distributions':packages,'required_distribution_versions_present':all(x['exact_version'] for x in packages.values()),'actual_pip_command_available':pip.returncode==0,'ci_python_version':'3.12.14','matches_ci_python_version':sys.version.split()[0]=='3.12.14','new_environment_prepared':False}
 report['fixed_alternate_interpreter_paths']={p:os.path.exists(p) for p in ['/usr/bin/python3.12','/usr/bin/python3.12.14','/usr/local/bin/python3.12','/home/qq/.local/bin/python3.12','/opt/hostedtoolcache/Python/3.12.14/x64/bin/python']}
 try:os.waitpid(-1,os.WNOHANG);raise AssertionError('unreaped child')
 except ChildProcessError:report['cleanup']={'complete':True,'terminal':'ECHILD'}
 report['passed']=True
except BaseException:
 report['error']=traceback.format_exc()
finally:
 report['elapsed_ns']=time.monotonic_ns()-start;save()
 print(json.dumps({'passed':report['passed'],'report':pin((ROOT/'REPORT.json').read_bytes()),'alias':ALIAS,'runtime_cache':report.get('known_runtime_cache_identity'),'elapsed_ns':report['elapsed_ns']},sort_keys=True),flush=True)
if not report['passed']:raise SystemExit(1)
