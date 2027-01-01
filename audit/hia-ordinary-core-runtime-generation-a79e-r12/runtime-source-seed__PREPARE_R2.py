import os,sys,json,hashlib,stat,time,subprocess,signal,ctypes,ast,base64,traceback
from pathlib import Path
def need(x, message):
    if not x:
        raise RuntimeError(message)

def native(st):
    return {k: getattr(st, k) for k in FIELDS}

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def wire(x):
    return (json.dumps(x, sort_keys=True, ensure_ascii=False, allow_nan=False) + '\n').encode()

def capture(path):
    path = Path(path)
    old = path.lstat()
    need(stat.S_ISREG(old.st_mode) and old.st_nlink == 1, 'ordinary single-link input: ' + str(path))
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        opened = os.fstat(fd)
        need(native(opened) == native(old), 'input changed on open')
        h = hashlib.sha256()
        n = 0
        while True:
            need(time.monotonic() < DEADLINE, 'original transport deadline')
            b = os.read(fd, 1048576)
            if not b:
                break
            n += len(b)
            h.update(b)
        need(native(os.fstat(fd)) == native(old) == native(path.lstat()), 'input changed during read')
    finally:
        os.close(fd)
    need(n == old.st_size, 'full input byte count')
    return {'path': str(path), 'bytes': n, 'sha256': h.hexdigest(), 'native9': native(old)}

def save(name, data):
    p = E / name
    with p.open('xb') as f:
        need(f.write(data) == len(data), 'short evidence write')
    need(p.read_bytes() == data, 'full evidence readback')
    return {'path': str(p), **pin(data)}

def group_absent(pid):
    try:
        os.killpg(pid, 0)
        return False
    except ProcessLookupError:
        return True

def command(label, argv, env=None):
    need(DEADLINE - time.monotonic() > 0, 'transport command deadline')
    out = E / (label + '.stdout')
    err = E / (label + '.stderr')
    started = time.monotonic()
    row = {'label': label, 'argv': argv, 'started': started, 'timed_out': False, 'cleanup_errors': []}
    records.append(row)
    p = None
    try:
        with out.open('xb') as o, err.open('xb') as e:
            p = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=o, stderr=e, env=env or ENV, cwd=ROOT, start_new_session=True)
            row['pid'] = p.pid
            try:
                p.wait(timeout=max(0.001, DEADLINE - time.monotonic()))
            except subprocess.TimeoutExpired:
                row['timed_out'] = True
                try:
                    os.killpg(p.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
            cleanup_end = min(DEADLINE, time.monotonic() + 3)
            if p.poll() is None:
                try:
                    p.wait(timeout=max(0.001, cleanup_end - time.monotonic()))
                except subprocess.TimeoutExpired:
                    try:
                        os.killpg(p.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    try:
                        p.wait(timeout=0.5)
                    except subprocess.TimeoutExpired:
                        row['cleanup_errors'].append('leader not reaped')
            while True:
                try:
                    child, _ = os.waitpid(-1, os.WNOHANG)
                    if child == 0:
                        if time.monotonic() >= cleanup_end:
                            row['cleanup_errors'].append('remaining descendant')
                            break
                        time.sleep(0.01)
                except ChildProcessError:
                    row['observed_echild'] = True
                    break
            row['returncode'] = p.returncode
            row['group_absent'] = group_absent(p.pid)
    except BaseException as ex:
        row['error'] = repr(ex)
        raise
    finally:
        row['finished'] = time.monotonic()
        if out.exists():
            row['stdout'] = capture(out)
        if err.exists():
            row['stderr'] = capture(err)
    need(row.get('returncode') == 0 and (not row['timed_out']) and row.get('observed_echild') and row.get('group_absent') and (not row['cleanup_errors']), 'complete command failed: ' + label)
    return out.read_bytes()
START=time.monotonic();DEADLINE=START+180
FIELDS=('st_dev','st_ino','st_uid','st_gid','st_mode','st_nlink','st_size','st_mtime_ns','st_ctime_ns')
C=json.loads(sys.stdin.buffer.read());ROOT=Path(C['root']);E=ROOT/'metadata'
need(not ROOT.exists() and ROOT.parent.resolve(strict=True)==ROOT.parent,'fresh canonical root required')
os.umask(0o022);ROOT.mkdir(mode=0o700);E.mkdir(mode=0o700)
records=[];closure=[];before={};git_before={};donors={}
R={'schema':'hepta.runtime.source-writer-normal-inputs.v1','status':'FAIL','whole_seconds':180,'cleanup_seconds':3,'project_executions':0,'commands':records,'closure':closure,'sources':{}}
save('INPUT.json',wire(C));save('OWNER.py',sys.orig_argv[sys.orig_argv.index('-c')+1].encode())
need(ctypes.CDLL(None,use_errno=True).prctl(36,1,0,0,0)==0,'subreaper required')
ENV={'PATH':'/usr/bin:/bin','HOME':'/home/qq','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null','GIT_OPTIONAL_LOCKS':'0','GIT_TERMINAL_PROMPT':'0'}
for k in ('HTTPS_PROXY','HTTP_PROXY','ALL_PROXY','NO_PROXY','https_proxy','http_proxy','all_proxy','no_proxy','SSL_CERT_FILE'):
 if k in os.environ:ENV[k]=os.environ[k]
if 'SSL_CERT_FILE' in os.environ:ENV['GIT_SSL_CAINFO']=os.environ['SSL_CERT_FILE']
original=C['original_inventory'];need(hashlib.sha256(original.encode()).hexdigest()==C['original_inventory_sha256'],'original inventory differs')
wanted={'require','now','native','read_file','tree_snapshot','git','object_sha','source_rows','logical','tree_objects'}
nodes=[n for n in ast.parse(original).body if isinstance(n,ast.FunctionDef) and n.name in wanted];need({n.name for n in nodes}==wanted,'complete helpers required')
S=dict(Path=Path,os=os,sys=sys,stat=stat,time=time,subprocess=subprocess,hashlib=hashlib,base64=base64,FILE_LIMIT=8<<30,TOTAL_LIMIT=24<<30,COUNT_LIMIT=65536)
exec(compile(ast.Module(body=nodes,type_ignores=[]),'<original inventory>','exec'),S)
def ns():return int(DEADLINE*1e9)
def g(label,args):return command(label,['/usr/bin/git',*args])
try:
 for label,d in C['sources'].items():
  p=ROOT/label
  if 'donor' in d:
   donor=Path(d['donor']);donors[str(donor)]=(None if d.get('git_only') is True else S['source_rows'](donor,ns()),S['tree_snapshot'](donor/'.git',ns()))
   g(label+'-clone',['-c','core.hooksPath=/dev/null','-c','core.fsmonitor=false','clone','--local','--no-hardlinks','--no-checkout',str(donor),str(p)])
  else:
   g(label+'-init',['init','--quiet',str(p)])
   g(label+'-remote',['-C',str(p),'remote','add','origin','https://github.com/TrillionniumFoundation/'+d['repo']+'.git'])
   depth=['--depth='+str(d['depth'])] if d['depth'] else []
   g(label+'-fetch',['-C',str(p),'-c','fetch.fsckObjects=true','fetch','--no-tags',*depth,'origin',d['head']])
  g(label+'-checkout',['-C',str(p),'-c','core.hooksPath=/dev/null','-c','core.fsmonitor=false','checkout','--detach',d['head']])
  need(not (p/'.git/objects/info/alternates').exists(),'shared alternates refused')
  if label=='runtime':need(not (p/'.git/shallow').exists(),'complete Runtime history required')
  g(label+'-fsck',['-C',str(p),'fsck','--full','--strict'])
  need(S['git'](p,['rev-parse','HEAD'],ns()).decode().strip()==d['head'],'HEAD differs')
  raw=S['git'](p,['cat-file','commit','HEAD'],ns());need(S['object_sha']('commit',raw)==d['head'],'raw commit differs')
  if 'raw_commit' in d:need(raw==d['raw_commit'].encode(),'selected raw commit differs')
  rows=S['source_rows'](p,ns());tree,_=S['tree_objects'](rows);need(tree==d['tree'],'full source tree differs')
  if 'files' in d:need(len(rows)==d['files'] and sum(x['bytes'] for x in rows.values())==d['bytes'],'source domain differs')
  need(S['git'](p,['status','--porcelain=v1','--untracked-files=all'],ns())==b'','dirty normal source')
  before[label]=rows;git_before[label]=S['tree_snapshot'](p/'.git',ns())
  R['sources'][label]={'path':str(p),'head':d['head'],'tree':tree,'files':len(rows),'bytes':sum(x['bytes'] for x in rows.values()),'commit':save(label+'.COMMIT.raw',raw),'source_before':save(label+'.SOURCE_BEFORE.json',wire(rows)),'git_before':save(label+'.GIT_BEFORE.json',wire(git_before[label]))}
 runtime=ROOT/'runtime';need(S['git'](runtime,['show','-s','--format=%P','HEAD'],ns()).decode().strip()==C['runtime_parent'],'sole parent differs');S['git'](runtime,['merge-base','--is-ancestor',C['runtime_parent'],'HEAD'],ns())
 R['status']='PASS_NORMAL_SOURCE_PREPARATION'
except BaseException as error:R['error']=repr(error);save('TRACEBACK.txt',traceback.format_exc().encode())
finally:
 for label,old in before.items():
  try:
   p=ROOT/label;after=S['source_rows'](p,ns());ga=S['tree_snapshot'](p/'.git',ns());R['sources'][label]['source_after']=save(label+'.SOURCE_AFTER.json',wire(after));R['sources'][label]['git_after']=save(label+'.GIT_AFTER.json',wire(ga));need(after==old and ga==git_before[label],'source/Git tail closure differs')
  except BaseException as error:closure.append({'domain':label,'error':repr(error)})
 for path,old in donors.items():
  try:need((None if old[0] is None else S['source_rows'](Path(path),ns()),S['tree_snapshot'](Path(path)/'.git',ns()))==old,'donor changed')
  except BaseException as error:closure.append({'domain':'donor','error':repr(error)})
 R['elapsed_seconds']=time.monotonic()-START
 if closure or time.monotonic()>=DEADLINE:R['status']='FAIL'
 rp=save('REPORT.json',wire(R));final={'status':R['status'],'report':rp,'elapsed_seconds':time.monotonic()-START,'closure':closure,'project_executions':0};save('FINAL.json',wire(final));print(json.dumps(final,sort_keys=True),flush=True)
raise SystemExit(0 if R['status']=='PASS_NORMAL_SOURCE_PREPARATION' and time.monotonic()<DEADLINE else 1)
