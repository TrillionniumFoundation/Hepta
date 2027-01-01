import hashlib,json,os,signal,stat,subprocess,time,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'source'
PLAN=json.loads((ROOT/'RECOVERY_PLAN.json').read_bytes())
START=time.monotonic(); DEADLINE=START+180
REPORT={'schema':'hepta.runtime.reviewed-source-restore.v1','status':'FAIL','project_executions':0,'ref_changes':0,'prior_physical_identities_reused':False,'commands':[],'closure':[]}
ENV={**os.environ,'GIT_OPTIONAL_LOCKS':'0','GIT_NO_REPLACE_OBJECTS':'1','GIT_NO_LAZY_FETCH':'1','GIT_TERMINAL_PROMPT':'0'}
CA_PATH=Path(os.environ['SSL_CERT_FILE'])
assert str(CA_PATH)==os.environ['REQUESTS_CA_BUNDLE']
ENV['GIT_SSL_CAINFO']=str(CA_PATH)
def pin(raw):
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def native(p):
 s=p.lstat();return {k:getattr(s,k) for k in ('st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns')}
def save(name,value):
 raw=(json.dumps(value,sort_keys=True,indent=2)+'\n').encode();(ROOT/name).write_bytes(raw);return pin(raw)
def command(argv,label):
 t=time.monotonic();record={'label':label,'argv':argv,'timed_out':False}
 p=subprocess.Popen(argv,cwd=ROOT,env=ENV,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
 try:out,err=p.communicate(timeout=max(0.001,DEADLINE-time.monotonic()-3))
 except subprocess.TimeoutExpired:
  record['timed_out']=True
  os.killpg(p.pid,signal.SIGKILL);out,err=p.communicate(timeout=3)
 record.update(returncode=p.returncode,elapsed_seconds=time.monotonic()-t,direct_child_reaped=p.poll() is not None)
 for key,data in [('stdout',out),('stderr',err)]:
  (ROOT/(label+'.'+key)).write_bytes(data);record[key]=pin(data)
 try:os.killpg(p.pid,0);record['group_observation']='present'
 except ProcessLookupError:record['group_observation']='absent'
 REPORT['commands'].append(record)
 assert p.returncode==0 and not record['timed_out'] and record['group_observation']=='absent',label
 return out
def git(*args):
 return ['git','-c','core.hooksPath=/dev/null','-c','core.fsmonitor=false','-c','http.sslVerify=true','--no-replace-objects','-C',str(SOURCE),*args]
try:
 assert not SOURCE.exists();SOURCE.mkdir()
 ca_before={'physical':native(CA_PATH),'content':pin(CA_PATH.read_bytes())};REPORT['platform_provided_ca']=dict(path=str(CA_PATH),**ca_before)
 command(['git','init','--quiet',str(SOURCE)],'01-init')
 command(git('fetch','--no-tags','--depth=1','--no-write-fetch-head',PLAN['repository'],*PLAN['heads'],PLAN['merge_base']),'02-fetch')
 command(git('checkout','--detach',PLAN['heads'][0]),'03-checkout')
 command(git('fsck','--full','--strict','--no-reflogs'),'04-fsck')
 assert {'physical':native(CA_PATH),'content':pin(CA_PATH.read_bytes())}==ca_before
 for index,row in enumerate(PLAN['delta']):
  assert time.monotonic()<DEADLINE
  p=SOURCE/row['path'];before=row['before']
  if before is None:assert not p.exists()
  else:assert pin(p.read_bytes())=={k:before[k] for k in ('bytes','sha256','git_blob')}
  if row['path'] in PLAN['custom_files']:raw=PLAN['custom_files'][row['path']]['after']['utf8'].encode()
  else:
   process=subprocess.run(git('cat-file','blob',row['after']['git_blob']),env=ENV,stdin=subprocess.DEVNULL,capture_output=True,check=True,timeout=max(.01,DEADLINE-time.monotonic()))
   raw=process.stdout
  assert pin(raw)=={k:row['after'][k] for k in ('bytes','sha256','git_blob')},row['path']
  p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);p.chmod(int(row['after']['mode'],8)&0o777)
 rows=[];physical={}
 for directory,dirs,files in os.walk(SOURCE,followlinks=False):
  if Path(directory)==SOURCE:dirs.remove('.git')
  for name in dirs:assert not (Path(directory)/name).is_symlink()
  for name in sorted(files):
   assert time.monotonic()<DEADLINE
   p=Path(directory)/name;rel=p.relative_to(SOURCE).as_posix();n=native(p)
   assert stat.S_ISREG(n['st_mode']) and n['st_nlink']==1
   raw=p.read_bytes();assert native(p)==n
   row={'path':rel,'mode':'100755' if n['st_mode']&0o111 else '100644',**pin(raw)}
   rows.append(row);physical[rel]=n
 rows.sort(key=lambda x:x['path'])
 assert len(rows)==PLAN['file_count'] and sum(r['bytes'] for r in rows)==PLAN['source_bytes']
 node={}
 for r in rows:
  d=node;parts=r['path'].split('/')
  for part in parts[:-1]:d=d.setdefault(part,{})
  assert parts[-1] not in d;d[parts[-1]]=(r['mode'],r['git_blob'])
 def tree(d):
  entries=[]
  for name,value in d.items():
   if isinstance(value,dict):mode='40000';oid=tree(value);key=name+'/'
   else:mode,oid=value;key=name
   entries.append((key.encode(),mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(oid)))
  raw=b''.join(v for _,v in sorted(entries));return hashlib.sha1(b'tree '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
 observed=tree(node);assert observed==PLAN['expected_tree']
 for name,n in physical.items():assert native(SOURCE/name)==n
 assert set((SOURCE/'.git/shallow').read_text().splitlines())==set(PLAN['heads']+[PLAN['merge_base']])
 REPORT.update(status='PASS_EXACT_REVIEWED_SOURCE_RESTORED',tree=observed,files=len(rows),bytes=sum(r['bytes'] for r in rows),source_rows=save('SOURCE_ROWS.json',rows),physical=save('SOURCE_PHYSICAL.json',physical),parent_heads=PLAN['heads'],merge_base=PLAN['merge_base'])
except BaseException as error:
 REPORT['failure']={'type':type(error).__name__,'message':str(error),'traceback':traceback.format_exc()}
finally:
 REPORT['elapsed_seconds']=time.monotonic()-START
 if REPORT['elapsed_seconds']>=180:REPORT['status']='FAIL'
 identity=save('REPORT.json',REPORT)
 print(json.dumps({'status':REPORT['status'],'report':identity,'elapsed_seconds':REPORT['elapsed_seconds'],'files':REPORT.get('files'),'tree':REPORT.get('tree'),'failure':REPORT.get('failure')},sort_keys=True),flush=True)
raise SystemExit(0 if REPORT['status'].startswith('PASS') else 1)
