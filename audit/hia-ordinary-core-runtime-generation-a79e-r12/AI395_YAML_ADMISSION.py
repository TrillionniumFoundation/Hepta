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
ROOT=TRANSPORT/"yaml-admission-r1";need(not ROOT.exists(),"fresh metadata destination required")
os.umask(0o077);ROOT.mkdir(mode=0o700);E=ROOT/"metadata";E.mkdir(mode=0o700);TMP=ROOT/"tmp";TMP.mkdir(mode=0o700)
WHEELS=ROOT/"wheels";WHEELS.mkdir(mode=0o700)
SOURCE=sys.orig_argv[sys.orig_argv.index("-c")+1].encode();save("OWNER.py",SOURCE)
libc=ctypes.CDLL(None,use_errno=True);need(libc.prctl(36,1,0,0,0)==0,"subreaper required")
ENV=dict(os.environ);ENV.update(PATH=str(PREFIX/"bin")+":/usr/bin:/bin",LANG="C.UTF-8",LC_ALL="C.UTF-8",PYTHONDONTWRITEBYTECODE="1",PYTHONNOUSERSITE="1",TMPDIR=str(TMP),PIP_DISABLE_PIP_VERSION_CHECK="1",PIP_NO_CACHE_DIR="1",PIP_NO_INPUT="1")
records=[];closure=[];before=None;frozen=None;mapped=None
report={"schema":"hepta.audit.ai395-final-source-yaml-admission.v1","status":"FAIL","whole_seconds":180,"cleanup_seconds":3,"project_executions":0,"commands":records,"closure":closure,"source_pair":None}
try:
 previous=capture(TRANSPORT/'metadata/REPORT.json')
 need(previous['bytes']==25151 and previous['sha256']=='560a1bf302cbb38309fdd76bbe3cd2d25739d109a78a9cf5d1cc4ffe06b2b868','completed transport report differs')
 prior=json.loads((TRANSPORT/'metadata/REPORT.json').read_bytes());need(prior['status']=='PASS_TRANSPORT_ONLY' and prior['closure']==[],'prior transport did not pass');report['previous_transport']=previous
 before=snapshot(PREFIX);need(len(before['files'])==10072 and sum(x['bytes'] for x in before['files'].values())==468492032,'complete10072 original prefix required')
 need(before==json.loads((TRANSPORT/'metadata/PRIVATE_AFTER.json').read_bytes()),'prefix differs from completed actual transport');save('PREFIX_BEFORE.json',wire(before))
 command('DOWNLOAD_PYYAML',[str(PYTHON),'-I','-B','-m','pip','--isolated','--disable-pip-version-check','--no-cache-dir','download','--index-url','https://pypi.org/simple','--only-binary=:all:','--no-deps','--dest',str(WHEELS),'PyYAML==6.0.3'])
 wheels=list(WHEELS.iterdir());need(len(wheels)==1 and wheels[0].suffix=='.whl','single exact wheel required');wheel=wheels[0];report['wheel']=capture(wheel)
 import zipfile
 with zipfile.ZipFile(wheel) as archive:
  need(archive.testzip() is None,'complete wheel CRC differs');names=archive.namelist();need(len(names)==len(set(names)) and all(not n.startswith('/') and '..' not in Path(n).parts for n in names),'invalid wheel member domain')
  metadata=[n for n in names if n.endswith('.dist-info/METADATA')];need(len(metadata)==1,'one package metadata required');raw=archive.read(metadata[0]).decode();need('\nName: PyYAML\n' in raw and '\nVersion: 6.0.3\n' in raw,'exact dependency package version differs');report['wheel_members']=names
 command('INSTALL_LOCAL_PYYAML',[str(PYTHON),'-I','-B','-m','pip','--isolated','--disable-pip-version-check','--no-cache-dir','install','--no-index','--no-deps','--no-compile','--report',str(E/'PIP_INSTALL_REPORT.json'),str(wheel)])
 frozen=snapshot(PREFIX);need(set(before['files'])<=set(frozen['files']) and all(before['files'][n]==frozen['files'][n] for n in before['files']),'original prefix regular file bytes/native9 changed')
 added=sorted(set(frozen['files'])-set(before['files']));allowed=('lib/python3.14/site-packages/yaml/','lib/python3.14/site-packages/_yaml/','lib/python3.14/site-packages/pyyaml-6.0.3.dist-info/')
 need(added and all(n.startswith(allowed) for n in added),'undeclared dependency path');report.update(added_paths=added,files=len(frozen['files']),bytes=sum(x['bytes'] for x in frozen['files'].values()));save('PREFIX_INSTALLED.json',wire(frozen))
 probe="import sys,json,pathlib,importlib.metadata,ssl,sqlite3,bz2,lzma,zlib,z3,jsonschema,yaml;print(json.dumps({'version':list(sys.version_info[:3]),'executable':sys.executable,'prefix':sys.prefix,'base_prefix':sys.base_prefix,'packages':{n:importlib.metadata.version(n) for n in ('jsonschema','z3-solver','setuptools','wheel','PyYAML')},'yaml_file':yaml.__file__,'yaml_smoke':yaml.safe_load('hia: 9'),'mapped_files':sorted({x.split()[-1] for x in pathlib.Path('/proc/self/maps').read_text().splitlines() if x.split()[-1].startswith('/')})},sort_keys=True))"
 report['probes']=[]
 for label,exe in [('DIRECT',str(PYTHON)),('BARE','python')]:
  result=json.loads(command(label,[exe,'-I','-B','-c',probe]));need(result['version']==[3,14,10] and result['prefix']==result['base_prefix']==str(PREFIX),'actual interpreter differs')
  need(result['packages']=={'jsonschema':'4.26.0','z3-solver':'4.15.4.0','setuptools':'78.1.1','wheel':'0.46.3','PyYAML':'6.0.3'} and result['yaml_smoke']=={'hia':9},'five dependency contract differs');report['probes'].append(result)
 need(report['probes'][0]['mapped_files']==report['probes'][1]['mapped_files'],'selected dependency mappings differ')
 mapped={name:capture(name) for name in report['probes'][0]['mapped_files']};save('MAPPED_BEFORE.json',wire(mapped));report['status']='PASS_TOOLS_ONLY'
except BaseException as error:
 report['error']=repr(error);save('TRACEBACK.txt',traceback.format_exc().encode())
finally:
 if frozen is not None:
  try:
   after=snapshot(PREFIX);save('PREFIX_AFTER.json',wire(after));need(after==frozen,'complete selected prefix changed during probes')
  except BaseException as error:closure.append({'domain':'prefix','error':repr(error)})
 if mapped is not None:
  try:
   after={name:capture(name) for name in mapped};save('MAPPED_AFTER.json',wire(after));need(after==mapped,'mapped file bytes/native9 changed')
  except BaseException as error:closure.append({'domain':'mapped-files','error':repr(error)})
 report['elapsed_seconds']=time.monotonic()-START
 if closure or time.monotonic()>=DEADLINE:report['status']='FAIL'
 rp=save('REPORT.json',wire(report));final={'status':report['status'],'report':rp,'elapsed_seconds':time.monotonic()-START,'whole_seconds':180,'closure':closure,'files':report.get('files'),'bytes':report.get('bytes'),'project_executions':0};save('FINAL.json',wire(final));print(json.dumps(final,sort_keys=True),flush=True)
raise SystemExit(0 if final['status']=='PASS_TOOLS_ONLY' and time.monotonic()<DEADLINE else 1)
