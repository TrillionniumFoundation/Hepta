import os, sys, json, hashlib, stat, time, subprocess, signal, ctypes, shlex, shutil, traceback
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

def snapshot(root):
    root = Path(root)
    need(root.resolve(strict=True) == root and root.is_dir(), 'canonical prefix required')
    files = {}
    dirs = {'.': native(root.lstat())}
    for parent, dnames, fnames in os.walk(root, followlinks=False):
        dnames.sort()
        fnames.sort()
        for name in dnames:
            p = Path(parent) / name
            st = p.lstat()
            need(stat.S_ISDIR(st.st_mode), 'prefix directory alias refused')
            dirs[p.relative_to(root).as_posix()] = native(st)
        for name in fnames:
            p = Path(parent) / name
            files[p.relative_to(root).as_posix()] = capture(p)
    return {'files': files, 'directories': dirs}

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
FIELDS=("st_dev","st_ino","st_uid","st_gid","st_mode","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
TRANSPORT=Path("/home/qq/HeptaRuntimeTasks/hia-final-source-python-rog-to-ai395-a79e-r1")
PREFIX=TRANSPORT/"python";PYTHON=PREFIX/"bin/python3.14"
ROOT=TRANSPORT/"yaml-admission-r3";need(not ROOT.exists(),"fresh metadata destination required")
os.umask(0o077);ROOT.mkdir(mode=0o700);E=ROOT/"metadata";E.mkdir(mode=0o700);TMP=ROOT/"tmp";TMP.mkdir(mode=0o700)
WHEELS=ROOT/"wheels";WHEELS.mkdir(mode=0o700)
SOURCE=sys.orig_argv[sys.orig_argv.index("-c")+1].encode();save("OWNER.py",SOURCE)
libc=ctypes.CDLL(None,use_errno=True);need(libc.prctl(36,1,0,0,0)==0,"subreaper required")
ENV=dict(os.environ);ENV.update(PATH=str(PREFIX/"bin")+":/usr/bin:/bin",LANG="C.UTF-8",LC_ALL="C.UTF-8",PYTHONDONTWRITEBYTECODE="1",PYTHONNOUSERSITE="1",TMPDIR=str(TMP),PIP_DISABLE_PIP_VERSION_CHECK="1",PIP_NO_CACHE_DIR="1",PIP_NO_INPUT="1")
records=[];closure=[];before=None;frozen=None;mapped=None
report={"schema":"hepta.audit.ai395-final-source-yaml-readmission.v3","status":"FAIL","whole_seconds":180,"cleanup_seconds":3,"project_executions":0,"commands":records,"closure":closure,"source_pair":None}
PROBE="import sys,json,pathlib,importlib.metadata,ssl,sqlite3,bz2,lzma,zlib,z3,jsonschema,yaml;print(json.dumps({'version':list(sys.version_info[:3]),'executable':sys.executable,'prefix':sys.prefix,'base_prefix':sys.base_prefix,'packages':{n:importlib.metadata.version(n) for n in ('jsonschema','z3-solver','setuptools','wheel','PyYAML')},'yaml_file':yaml.__file__,'yaml_smoke':yaml.safe_load('hia: 9'),'mapped_files':sorted({x.split()[-1] for x in pathlib.Path('/proc/self/maps').read_text().splitlines() if x.split()[-1].startswith('/')})},sort_keys=True))"

def capture_mapping(name):
 path=Path(name)
 if path.is_relative_to(PREFIX):return capture(path)
 need(path.is_relative_to(Path('/usr/lib')) and path.resolve(strict=True)==path,'mapped system file outside canonical declared native library domain')
 old=path.lstat();need(stat.S_ISREG(old.st_mode) and old.st_uid==0 and old.st_nlink>=1 and not old.st_mode&0o022,'mapped system file is not protected root-owned regular storage')
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:
  need(native(os.fstat(fd))==native(old),'system mapping changed on open');h=hashlib.sha256();n=0
  while True:
   need(time.monotonic()<DEADLINE,'original admission deadline');part=os.read(fd,1048576)
   if not part:break
   n+=len(part);h.update(part)
  need(native(os.fstat(fd))==native(old)==native(path.lstat()),'mapped system library identity changed')
 finally:os.close(fd)
 need(n==old.st_size,'incomplete mapped library read')
 return {'path':str(path),'bytes':n,'sha256':h.hexdigest(),'native9':native(old),'mapping_scope':'root-owned-system-library-with-exact-observed-link-count'}

try:
 previous=TRANSPORT/'yaml-admission-r1/metadata/REPORT.json';reference=capture(previous)
 need(reference['bytes']==19755 and reference['sha256']=='8335033c198b68e8df16e3333a2ca4a4470e1edc6d62ddb32e889e85a58165a5','original failed metadata record differs')
 prior=json.loads(previous.read_bytes());need(prior['status']=='FAIL' and prior['error']=="RuntimeError('selected dependency mappings differ')" and prior['closure']==[],'exact original mapping failure required')
 need(len(prior['commands'])==4 and all(c['returncode']==0 and not c['timed_out'] and not c['cleanup_errors'] for c in prior['commands']),'original installation/probes did not all pass')
 second=TRANSPORT/'yaml-admission-r2/metadata/REPORT.json';second_pin=capture(second);need(second_pin['bytes']==16910 and second_pin['sha256']=='be8297ee06ae6bdef5689d49f0e953ac409e502eae791a98a779885527c8373d','second original failure differs');report['second_failed_admission']=second_pin
 report['previous_failed_admission']=reference;report['dependency_installs']=0;report['original_failure_unchanged']=True
 before=snapshot(PREFIX);need(len(before['files'])==10099 and sum(v['bytes'] for v in before['files'].values())==471337256,'full installed prefix differs')
 need(before==json.loads((TRANSPORT/'yaml-admission-r1/metadata/PREFIX_AFTER.json').read_bytes()),'current complete physical prefix differs from installation tail')
 original=json.loads((TRANSPORT/'metadata/PRIVATE_AFTER.json').read_bytes());need(len(original['files'])==10072 and all(before['files'][k]==v for k,v in original['files'].items()),'one of original10072 files changed')
 need(sorted(set(before['files'])-set(original['files']))==prior['added_paths'],'exact27 added package members differ')
 frozen=before;save('PREFIX_BEFORE.json',wire(before));report.update(files=len(before['files']),bytes=sum(v['bytes'] for v in before['files'].values()),added_paths=prior['added_paths'],wheel=prior['wheel'])
 wheel=capture(prior['wheel']['path']);need(wheel==prior['wheel'],'original downloaded wheel moved or changed')
 direct=capture(PYTHON);bare=capture(PREFIX/'bin/python');need(direct['bytes']==bare['bytes']==17856 and direct['sha256']==bare['sha256'],'explicit direct/bare executable bytes differ')
 report['executable_aliases']={'direct':direct,'bare':bare,'same_full_file_bytes':True};report['probes']=[]
 for label,exe in [('DIRECT',str(PYTHON)),('BARE','python')]:
  result=json.loads(command(label,[exe,'-I','-B','-c',PROBE]));need(result['version']==[3,14,10] and result['prefix']==result['base_prefix']==str(PREFIX),'selected interpreter differs')
  need(result['packages']=={'jsonschema':'4.26.0','z3-solver':'4.15.4.0','setuptools':'78.1.1','wheel':'0.46.3','PyYAML':'6.0.3'} and result['yaml_smoke']=={'hia':9},'five exact dependency pins differ');report['probes'].append(result)
 a=set(report['probes'][0]['mapped_files']);b=set(report['probes'][1]['mapped_files'])
 need(a-b=={str(PYTHON)} and b-a=={str(PREFIX/'bin/python')},'mapping difference extends beyond the two admitted identical executable files')
 mapped={name:capture_mapping(name) for name in sorted(a|b)};save('MAPPED_BEFORE.json',wire(mapped));report['mapping_relation']='common files identical plus two explicitly admitted full-byte-equal Python executables with their own native9 identities';report['status']='PASS_TOOLS_ONLY'

except BaseException as error:
 report['error']=repr(error);save('TRACEBACK.txt',traceback.format_exc().encode())
finally:
 if frozen is not None:
  try:
   after=snapshot(PREFIX);save('PREFIX_AFTER.json',wire(after));need(after==frozen,'complete selected prefix changed during probes')
  except BaseException as error:closure.append({'domain':'prefix','error':repr(error)})
 if mapped is not None:
  try:
   after={name:capture_mapping(name) for name in mapped};save('MAPPED_AFTER.json',wire(after));need(after==mapped,'mapped file bytes/native9 changed')
  except BaseException as error:closure.append({'domain':'mapped-files','error':repr(error)})
 report['elapsed_seconds']=time.monotonic()-START
 if closure or time.monotonic()>=DEADLINE:report['status']='FAIL'
 rp=save('REPORT.json',wire(report));final={'status':report['status'],'report':rp,'elapsed_seconds':time.monotonic()-START,'whole_seconds':180,'closure':closure,'files':report.get('files'),'bytes':report.get('bytes'),'project_executions':0};save('FINAL.json',wire(final));print(json.dumps(final,sort_keys=True),flush=True)
raise SystemExit(0 if final['status']=='PASS_TOOLS_ONLY' and time.monotonic()<DEADLINE else 1)
