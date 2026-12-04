"""Read all members of the original 2a release; no product/native execution."""
from pathlib import Path
from hashlib import sha256,sha1
import ast,json,os,re,stat,struct,subprocess,time,traceback
T=Path('/home/qq/HeptaRuntimeTasks/hia-worker-sha-final-2a-20261204-b1359-v1')
OUT=Path('/home/qq/HeptaRuntimeTasks/hia-2a-release-members-readback-20261204-b1359-v2')
HEAD='2a03549ad6e9a6bf616a182b3888d10bdb2e134b'
TREE='b18e30cf14f211b24b94ae4122ca40c3ac5132d8'
DIGEST='379b6828bbd73513ad420a99e108cb75ab9eb578d4611f6cd1a7a3a3dbd19bc0'
PACKAGE=T/'chain-v1/release/store.hiapack'
DEPOT=T/'chain-v1/depot'/DIGEST
SOURCE=T/'hepta/tools/hia_native_cold_chain.py'
os.umask(0o077);OUT.mkdir(mode=0o700)
start=time.monotonic_ns()
report={'schema':'hepta.hia.2a-original-release-member-readback.v1','passed':False,'source':{'commit':HEAD,'tree':TREE},'native_executions':0,'whole_worker_qualified':False,'actual_mcp_qualified':False,'original_failed_observer_preserved':True}
def stamp(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def capture(path,limit,*,single_link=True):
 assert path.is_absolute() and path.parent.resolve(strict=True)==path.parent
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
 try:
  s=os.fstat(fd);assert stat.S_ISREG(s.st_mode) and (not single_link or s.st_nlink==1) and s.st_nlink>=1 and s.st_uid==os.geteuid() and 0<=s.st_size<=limit
  chunks=[]
  while b:=os.read(fd,1048576):chunks.append(b)
  raw=b''.join(chunks)
  assert len(raw)==s.st_size and stamp(s)==stamp(os.fstat(fd))==stamp(path.lstat())
  return raw,stamp(s)
 finally:os.close(fd)
def pin(raw):return {'bytes':len(raw),'sha256':sha256(raw).hexdigest()}
def git_id():
 result={}
 for name,arg in [('commit','HEAD'),('tree','HEAD^{tree}')]:
  p=subprocess.run(['/usr/bin/git','--no-replace-objects','-C',str(T/'hepta'),'rev-parse',arg],capture_output=True,timeout=5,env={'PATH':'/usr/bin:/bin','GIT_OPTIONAL_LOCKS':'0'})
  assert p.returncode==0 and p.stderr==b''
  result[name]=p.stdout.decode().strip()
 assert result=={'commit':HEAD,'tree':TREE}
 return result
def dirs():
 result={}
 for path in [DEPOT,*DEPOT.parents,PACKAGE.parent,*PACKAGE.parent.parents,SOURCE.parent,*SOURCE.parent.parents]:
  if str(path) in result:continue
  s=path.lstat();assert stat.S_ISDIR(s.st_mode)
  result[str(path)]=stamp(s)
 return result
try:
 own,own_st=capture(Path(__file__),65536);report['reader']={'path':str(Path(__file__)),**pin(own),'physical':own_st}
 git_id();source_raw,source_st=capture(SOURCE,65536)
 assert pin(source_raw)=={'bytes':39020,'sha256':'68ede1fa324a3ef427e091fdda35cf907afd8f2be9c3ae670644b8baee4a0d66'}
 git_blob=sha1(b'blob '+str(len(source_raw)).encode()+b'\0'+source_raw).hexdigest()
 tree=subprocess.run(['/usr/bin/git','--no-replace-objects','-C',str(T/'hepta'),'ls-tree',HEAD,'--','tools/hia_native_cold_chain.py'],capture_output=True,timeout=5,env={'PATH':'/usr/bin:/bin','GIT_OPTIONAL_LOCKS':'0'})
 assert tree.returncode==0 and tree.stderr==b'' and tree.stdout.decode().strip()=='100644 blob '+git_blob+'\ttools/hia_native_cold_chain.py'
 selected=[]
 names={'pin','regular','collection_members'}
 constants={'COLLECTION_LIMIT','COLLECTION_MANIFEST_LIMIT','COLLECTION_VOLUME_LIMIT'}
 for node in ast.parse(source_raw,filename=str(SOURCE)).body:
  if isinstance(node,ast.FunctionDef) and node.name in names:selected.append(node)
  elif isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id in constants:selected.append(node)
 assert {n.name for n in selected if isinstance(n,ast.FunctionDef)}==names
 assert {n.targets[0].id for n in selected if isinstance(n,ast.Assign)}==constants
 namespace={'Path':Path,'sha256':sha256,'os':os,'stat':stat,'re':re,'struct':struct}
 exec(compile(ast.Module(body=selected,type_ignores=[]),str(SOURCE),'exec'),namespace)
 report['original_parser']={'path':str(SOURCE),**pin(source_raw),'git_blob':git_blob,'physical':source_st,'captured_full_functions':sorted(names),'captured_constants':sorted(constants)}
 # Parent directory custody starts after the new output namespace was created.
 before_dirs=dirs()
 package_raw,package_st=capture(PACKAGE,namespace['COLLECTION_LIMIT'],single_link=False)
 assert pin(package_raw)=={'bytes':314617743,'sha256':DIGEST}
 assert namespace['regular'](PACKAGE,namespace['COLLECTION_LIMIT'],single_link=False,mode=0o400)==package_raw
 report['package_original_contract']={'single_link_required':False,'mode':0o400,'captured_link_count':package_st[5]}
 failed_raw,failed_st=capture(Path('/home/qq/HeptaRuntimeTasks/hia-2a-release-members-readback-20261204-b1359-v1/REPORT.json'),65536)
 assert pin(failed_raw)=={'bytes':2147,'sha256':'2b571abc7d41d7747e9d6bdfea02d6f36add5b9f4324cdaad794d93f73eb14e8'}
 report['prior_reader_failure']={**pin(failed_raw),'job_id':'1a240b1cd6b-e37d-91d5','preserved':True,'actual_product_execution':False}
 members,collection=namespace['collection_members'](package_raw,DIGEST)
 assert len(members)==369 and sorted(p.name for p in DEPOT.iterdir())==sorted(members)
 actual={}
 for name,row in members.items():
  path=DEPOT/name
  raw,identity=capture(path,row['bytes'])
  assert namespace['regular'](path,row['bytes'],mode=row['mode'])==raw
  assert pin(raw)=={k:row[k] for k in ('bytes','sha256')}
  assert raw==package_raw[row['offset']:row['offset']+row['bytes']]
  actual[name]={**row,'depot_path':str(path),'depot_physical':identity}
 # Complete second physical reads at the original paths, never a serialized PASS.
 for name,row in actual.items():
  raw,identity=capture(DEPOT/name,row['bytes'])
  assert identity==row['depot_physical'] and pin(raw)=={k:row[k] for k in ('bytes','sha256')}
  assert raw==package_raw[row['offset']:row['offset']+row['bytes']]
 assert sorted(p.name for p in DEPOT.iterdir())==sorted(actual)
 assert capture(PACKAGE,namespace['COLLECTION_LIMIT'],single_link=False)==(package_raw,package_st)
 assert capture(SOURCE,65536)==(source_raw,source_st) and capture(Path(__file__),65536)==(own,own_st)
 assert dirs()==before_dirs
 git_id()
 report.update(passed=True,package={'path':str(PACKAGE),**pin(package_raw),'physical':package_st},depot=str(DEPOT),collection=collection,members=actual,directory_custody=before_dirs,all_members_full_bytes_modes_offsets_equal=True,all_original_inputs_full_terminal_reread=True)
except BaseException:report['error']=traceback.format_exc()
report['elapsed_ns']=time.monotonic_ns()-start
raw=json.dumps(report,indent=2,sort_keys=True).encode()+b'\n'
fd=os.open(OUT/'REPORT.json',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o400)
try:
 n=0
 while n<len(raw):n+=os.write(fd,raw[n:])
 os.fsync(fd)
finally:os.close(fd)
assert capture(OUT/'REPORT.json',len(raw))[0]==raw
print(json.dumps({'passed':report['passed'],'report':pin(raw),'output':str(OUT),'native_executions':0},sort_keys=True),flush=True)
raise SystemExit(0 if report['passed'] else 1)
