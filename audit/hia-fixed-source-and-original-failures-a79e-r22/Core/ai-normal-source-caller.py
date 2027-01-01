import base64,hashlib,json,os,signal,ssl,stat,subprocess,sys,time,traceback,zlib
from pathlib import Path

START=time.monotonic();DEADLINE=START+180
ROOT=Path('/home/qq/HeptaRuntimeTasks/hia-coreC7-main1fe-source-replay-a79e-r1')
DONOR=Path('/home/qq/HeptaRuntimeTasks/hia-coreC7-normal-source-a79e-r1/source')
HEAD='81fdf62dd4f2c4f578d71bb8f6f3629816a69195'
TREE='01e415ce0e1afe54c027d67e482075b392938385'
PARENTS=['0605017aae16820ec4dbb1a948b3d87914a5bd5f','1fe82d439c037ae4895b3fe317e331fb77c6462e']
assert not ROOT.exists();ROOT.mkdir(mode=0o700)
OUT=ROOT/'source-preparation';OUT.mkdir(mode=0o700);REPO=ROOT/'source'
R={'schema':'hepta.audit.c7-main1fe-ai395-normal-source.v1','status':'FAIL','commands':[],
   'project_execution':False,'full_history_claimed':False,'budget':180,'cleanup':3,
   'head':HEAD,'tree':TREE,'ordered_parents':PARENTS,'donor':str(DONOR),'source':str(REPO),'closure':[]}
FIELDS=('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')
def native(s):return {k:getattr(s,k) for k in FIELDS}
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def wire(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
def save(name,b):
 p=OUT/name
 with p.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
 assert p.read_bytes()==b
 return {'path':str(p),**pin(b)}
def read(p,single=False,body=False):
 a=p.lstat();assert stat.S_ISREG(a.st_mode) and (not single or a.st_nlink==1),str(p)
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
 try:
  assert native(os.fstat(fd))==native(a);h=hashlib.sha256();g=hashlib.sha1();g.update(b'blob '+str(a.st_size).encode()+b'\0');parts=[];n=0
  while True:
   b=os.read(fd,1024*1024)
   if not b:break
   n+=len(b);h.update(b);g.update(b)
   if body:parts.append(b)
  assert n==a.st_size and native(os.fstat(fd))==native(a) and native(p.lstat())==native(a),str(p)
  row={'bytes':n,'sha256':h.hexdigest(),'git_blob':g.hexdigest(),'native9':native(a)}
  return (row,b''.join(parts)) if body else row
 finally:os.close(fd)
def snapshot(root,single=False):
 files={};dirs={}
 def walk(p):
  a=p.lstat();assert stat.S_ISDIR(a.st_mode) and not p.is_symlink(),str(p)
  rel=p.relative_to(root).as_posix();names=sorted(os.listdir(p));dirs[rel]={'native9':native(a),'entries':names}
  for name in names:
   q=p/name;s=q.lstat()
   if stat.S_ISDIR(s.st_mode):walk(q)
   else:files[q.relative_to(root).as_posix()]=read(q,single)
  assert sorted(os.listdir(p))==names and native(p.lstat())==native(a),str(p)
 walk(root);return {'files':files,'directories':dirs}
E={k:v for k,v in os.environ.items() if k in ('HOME','PATH','HTTP_PROXY','HTTPS_PROXY','ALL_PROXY','NO_PROXY','http_proxy','https_proxy','all_proxy','no_proxy')}
CA=Path(ssl.get_default_verify_paths().cafile).resolve(strict=True)
E.update(LANG='C',LC_ALL='C',GIT_SSL_CAINFO=str(CA),GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null',GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0')
os.umask(0o022);donor_before=None;tools_before=None
def run(label,argv,cap=60):
 remaining=min(cap,DEADLINE-time.monotonic()-3);assert remaining>0
 row={'label':label,'argv':argv,'timeout':remaining,'timed_out':False};R['commands'].append(row);t=time.monotonic();p=None
 try:
  with (OUT/(label+'.stdout')).open('xb') as o,(OUT/(label+'.stderr')).open('xb') as e:
   p=subprocess.Popen(argv,cwd=REPO if REPO.exists() else ROOT,env=E,stdout=o,stderr=e,start_new_session=True)
   row['pid']=p.pid
   try:p.wait(timeout=remaining)
   except subprocess.TimeoutExpired:row['timed_out']=True;os.killpg(p.pid,signal.SIGKILL);p.wait(timeout=3)
  row['returncode']=p.returncode
  for stream in ('stdout','stderr'):row[stream]=read(OUT/(label+'.'+stream),True)
  try:os.killpg(p.pid,0);row['group_absent']=False
  except ProcessLookupError:row['group_absent']=True
  try:os.waitpid(p.pid,os.WNOHANG);row['ECHILD']=False
  except ChildProcessError:row['ECHILD']=True
  assert p.returncode==0 and not row['timed_out'] and row['group_absent'] and row['ECHILD'],row
  return (OUT/(label+'.stdout')).read_bytes()
 finally:
  if p and p.poll() is None:os.killpg(p.pid,signal.SIGKILL);p.wait(timeout=3)
  row['elapsed']=time.monotonic()-t;save(label+'.RETURNED.json',wire(row));print(json.dumps({'label':label,'rc':row.get('returncode'),'elapsed':row['elapsed']}),flush=True)
try:
 raw_input=sys.stdin.buffer.read();payload=json.loads(raw_input);save('INPUT.json',raw_input);save('RUN.py',sys.orig_argv[-1].encode())
 z=payload['rows'];compressed=base64.b64decode(z['base64'],validate=True)
 assert pin(compressed)=={k:z['compressed'][k] for k in ('bytes','sha256')}
 raw=zlib.decompress(compressed,-15)
 assert pin(raw)=={'bytes':1664796,'sha256':'43874a713d32378384bf508483e8c7881ad8029ad9d2e38cc9bdcd83fa3940d4'}
 expected=json.loads(raw);assert len(expected)==7452 and sum(x['bytes'] for x in expected)==301379942
 save('EXPECTED_ROWS.json',raw)
 tools_before={str(p):read(p) for p in (CA,Path('/usr/bin/git'),Path(sys.executable).resolve(strict=True))};save('TOOLS_BEFORE.json',wire(tools_before))
 donor_before=snapshot(DONOR);save('DONOR_BEFORE.json',wire(donor_before))
 assert run('01-donor-head',['/usr/bin/git','-C',str(DONOR),'rev-parse','HEAD'],15).decode().strip()==PARENTS[0]
 R['donor_shallow_boundaries']=(DONOR/'.git/shallow').read_text().splitlines() if (DONOR/'.git/shallow').exists() else []
 run('02-clone',['/usr/bin/git','clone','--no-local','--no-hardlinks','--no-checkout',str(DONOR),str(REPO)],60)
 run('03-origin',['/usr/bin/git','remote','set-url','origin','https://github.com/TrillionniumFoundation/Hepta.git'],15)
 run('04-fetch',['/usr/bin/git','-c','http.sslVerify=true','fetch','--no-tags','--depth=1','origin',HEAD],75)
 commit=run('05-commit',['/usr/bin/git','cat-file','commit',HEAD],15)
 assert hashlib.sha1(b'commit '+str(len(commit)).encode()+b'\0'+commit).hexdigest()==HEAD
 header=commit.split(b'\n\n',1)[0].splitlines()
 assert header[0]==('tree '+TREE).encode() and [x[7:].decode() for x in header if x.startswith(b'parent ')]==PARENTS
 R['raw_commit']=save('RAW_COMMIT.bin',commit)
 run('06-checkout',['/usr/bin/git','checkout','--detach',HEAD],30)
 run('07-fsck',['/usr/bin/git','fsck','--full','--strict'],60)
 tree=run('08-tree',['/usr/bin/git','ls-tree','-r','-z',HEAD],15);save('TREE.bin',tree);rows=[]
 for entry in tree.split(b'\0'):
  if not entry:continue
  h,n=entry.split(b'\t',1);mode,kind,oid=h.decode().split();assert kind=='blob' and mode in ('100644','100755')
  path=n.decode();p=REPO/path;record=read(p,True)
  assert record['native9']['st_uid']==os.geteuid() and stat.S_IMODE(record['native9']['st_mode'])==int(mode[-3:],8) and record['git_blob']==oid,path
  rows.append({'path':path,'mode':mode,'git_blob':oid,'bytes':record['bytes'],'sha256':record['sha256']})
 assert rows==expected
 R['rows']=save('SOURCE_ROWS.json',wire(rows));R['files']=len(rows);R['bytes']=sum(x['bytes'] for x in rows)
 assert not run('09-status',['/usr/bin/git','status','--porcelain=v1','--untracked-files=all'],15)
 R['shallow_boundaries']=(REPO/'.git/shallow').read_text().splitlines() if (REPO/'.git/shallow').exists() else []
 full=snapshot(REPO,True);R['source_physical']=save('SOURCE_PHYSICAL.json',wire(full))
 assert snapshot(REPO,True)==full
 R['status']='PASS_EXACT_SOURCE_ONLY'
except BaseException as e:R['error']={'type':type(e).__name__,'message':str(e),'traceback':traceback.format_exc()}
finally:
 if donor_before is not None:
  try:
   after=snapshot(DONOR);R['donor_after']=save('DONOR_AFTER.json',wire(after));assert after==donor_before
  except BaseException as e:R['closure'].append({'domain':'donor','error':repr(e)})
 if tools_before is not None:
  try:
   after={p:read(Path(p)) for p in tools_before};R['tools_after']=save('TOOLS_AFTER.json',wire(after));assert after==tools_before
  except BaseException as e:R['closure'].append({'domain':'tools','error':repr(e)})
 if R['closure'] or time.monotonic()>=DEADLINE:R['status']='FAIL'
 R['elapsed']=time.monotonic()-START;ref=save('REPORT.json',wire(R));print(json.dumps({'status':R['status'],'report':ref,'elapsed':R['elapsed'],'error':R.get('error'),'closure':R['closure']}),flush=True)
 if time.monotonic()>=DEADLINE:
  R['status']='FAIL';save('LATE_RETURN.json',wire({'status':'FAIL','reason':'metadata_deadline','elapsed':time.monotonic()-START}))
raise SystemExit(0 if R['status']=='PASS_EXACT_SOURCE_ONLY' and time.monotonic()<DEADLINE else 1)
