from pathlib import Path
from hashlib import sha1, sha256
import ctypes, json, os, shutil, signal, stat, subprocess, sys, time, traceback

class WorkflowInterrupted(BaseException):
    pass

class WorkflowProcessOwner:
    """Ordinary Linux descendants; no privileged/PID-namespace isolation claim.

    Uses the repository owner's single-threaded subreaper, retained waitid
    identity and final ECHILD mechanism. This is an audit wrapper owner; the
    product's separate 180+3 second owner and its interface remain unchanged.
    """

    def __init__(self):
        self.enabled = False
        self.cleaning = False
        self.hold = False
        self.signals = []
        assert sys.platform == 'linux' and hasattr(os, 'WNOWAIT')
        assert signal.getsignal(signal.SIGCHLD) == signal.SIG_DFL
        assert not self.children(), 'fresh workflow owner already has children'
        try:
            os.waitid(os.P_ALL, 0, os.WEXITED | os.WNOHANG | os.WNOWAIT)
        except ChildProcessError:
            pass
        else:
            raise RuntimeError('fresh workflow owner lacks kernel ECHILD')
        parent = os.getppid()
        libc = ctypes.CDLL(None, use_errno=True)
        libc.prctl.restype = ctypes.c_int
        assert libc.prctl(36, 1, 0, 0, 0) == 0, 'subreaper unavailable'
        observed = ctypes.c_int()
        assert libc.prctl(37, ctypes.byref(observed), 0, 0, 0) == 0 and observed.value == 1
        self.enabled = True
        for number in (signal.SIGTERM, signal.SIGINT):
            signal.signal(number, self.interrupt)
        assert libc.prctl(1, signal.SIGTERM, 0, 0, 0) == 0, 'parent-death notification unavailable'
        assert os.getppid() == parent, 'workflow owner parent changed'

    def interrupt(self, number, _frame):
        self.signals.append(number)
        if not self.cleaning:
            raise WorkflowInterrupted('received signal %d' % number)

    @staticmethod
    def identity(pid):
        raw = Path('/proc/%d/stat' % pid).read_bytes()
        assert len(raw) <= 65536 and raw.startswith((str(pid) + ' (').encode())
        end = raw.rfind(b')')
        fields = raw[end + 2:].split()
        assert end >= 0 and len(fields) >= 20
        return {'pid': pid, 'ppid': int(fields[1]), 'pgid': int(fields[2]),
                'sid': int(fields[3]), 'start_ticks': int(fields[19])}

    @classmethod
    def children(cls):
        tasks = list(Path('/proc/self/task').iterdir())
        assert len(tasks) == 1 and tasks[0].name == str(os.getpid()), 'owner must remain single-threaded'
        entries = [p for p in Path('/proc').iterdir() if p.name.isdigit()]
        assert len(entries) <= 16384, 'process metadata enumeration bound exceeded'
        result = []
        for entry in entries:
            try:
                item = cls.identity(int(entry.name))
            except (FileNotFoundError, ProcessLookupError):
                continue
            if item['ppid'] == os.getpid():
                result.append(item)
        assert len(result) <= 4096, 'owned child bound exceeded'
        return result

    def finish(self, child=None):
        if self.hold:
            return {'complete': False, 'observed_echild': False,
                    'external_operator_unit_cleanup_required': True,
                    'error': 'earlier cleanup could not confirm the owned tree is empty'}
        began = time.monotonic()
        end = began + 3.0
        result = {'mechanism': 'Linux subreaper + waitid(WNOWAIT) + terminal ECHILD',
                  'cleanup_budget_seconds': 3, 'complete': False, 'observed_echild': False,
                  'live_children_killed': [], 'reaped': [], 'errors': []}
        signalled = set()
        self.cleaning = True
        try:
            assert self.enabled, 'subreaper was not enabled'
            while time.monotonic() < end:
                for item in self.children():
                    assert time.monotonic() < end, 'cleanup deadline expired'
                    pid, key = item['pid'], (item['pid'], item['start_ticks'])
                    # No handler/thread reaps here. The unreaped direct-child
                    # identity prevents PID reuse between observation and kill.
                    info = os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
                    if info is None and key not in signalled:
                        try:
                            os.kill(pid, signal.SIGKILL)
                        except ProcessLookupError:
                            assert os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT) is not None
                        signalled.add(key)
                        result['live_children_killed'].append(item)
                while time.monotonic() < end:
                    try:
                        info = os.waitid(os.P_ALL, 0, os.WEXITED | os.WNOHANG | os.WNOWAIT)
                    except ChildProcessError:
                        result['observed_echild'] = True
                        break
                    if info is None:
                        break
                    item = self.identity(info.si_pid)
                    assert item['ppid'] == os.getpid()
                    pid, status = os.waitpid(info.si_pid, os.WNOHANG)
                    assert pid == info.si_pid
                    code = os.waitstatus_to_exitcode(status)
                    result['reaped'].append(dict(item, returncode=code))
                    assert len(result['reaped']) <= 16384, 'cleanup event bound exceeded'
                    if child is not None and pid == child.pid:
                        child.returncode = code
                if result['observed_echild']:
                    break
                time.sleep(min(0.01, max(0.0, end - time.monotonic())))
            result['remaining_direct_children'] = self.children()
            result['complete'] = bool(result['observed_echild'] and not result['remaining_direct_children']
                                      and time.monotonic() <= end)
        except BaseException as error:
            result['errors'].append(type(error).__name__ + ': ' + str(error))
        finally:
            result['elapsed_seconds'] = time.monotonic() - began
            result['complete'] = bool(result['complete'] and not result['errors']
                                      and result['elapsed_seconds'] <= 3.0)
            result['interrupted_signals'] = list(self.signals)
            result['external_operator_unit_cleanup_required'] = not result['complete']
            self.hold = not result['complete']
            self.cleaning = False
        return result

os.umask(0o022)
assert sys.flags.isolated == 1 and sys.flags.optimize == 0 and sys.dont_write_bytecode
base = Path('/home/qq/hia-audit-96e358051fdd-backend-final-F4-v2/source')
original_map = base.parent / 'INPUTS.json'
original_python = Path('/home/qq/hia-audit-96e358051fdd-verifier-F2-default-native-v1/venv/bin/python')
original_venv = original_python.parent.parent
root = Path('/home/qq/hia-audit-96e358051fdd-root-F4-default-native-v1')
root.mkdir(mode=0o700, exist_ok=False)
target = root / 'source'; target.mkdir(mode=0o700)
venv = root / 'venv'
head = '017242f1b0464149237165772a1d83fb01fbe3ca'
tree = 'd363c81b38d4b4ad4eb09f8cc648956382b67df1'
parent = '17cd3de53a8da933cbe3425a3e5e11c2469c747e'
started=time.monotonic();deadline=started+1800
cleared=[k for k in os.environ if k.startswith(('GIT_','HIA_','HEPTA_HIA_')) or k in ('PYTHONPATH','PYTHONHOME','PYTHONOPTIMIZE','PYTHONPYCACHEPREFIX')]
env={k:v for k,v in os.environ.items() if k not in cleared}
env.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0',PYTHONDONTWRITEBYTECODE='1')
warnings=[]

def remaining():
    value = deadline - time.monotonic()
    if value <= 0: raise TimeoutError('source materialization budget expired')
    return value

def run(source, args, data=None):
    return subprocess.run(['/usr/bin/git', '--no-replace-objects', '-C', str(source), *args], env=env, input=data, capture_output=True, timeout=remaining())

def g(source, *args, data=None, allow_stderr=False):
    result = run(source, args, data)
    if result.stderr:
        warnings.append({'source': str(source), 'args': list(args), 'stderr': result.stderr.decode('utf-8', 'replace')})
    assert result.returncode == 0 and (allow_stderr or not result.stderr), (args, result.returncode, result.stderr)
    return result.stdout

def pin(raw): return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}

def regular(path):
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    with os.fdopen(descriptor, 'rb') as stream:
        first = os.fstat(stream.fileno()); assert stat.S_ISREG(first.st_mode) and first.st_nlink == 1
        raw = stream.read(); last = os.fstat(stream.fileno())
    identity = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_mode, value.st_mtime_ns, value.st_ctime_ns)
    assert identity(first) == identity(last) == identity(path.lstat())
    return raw, stat.S_IMODE(first.st_mode)

def capture(source, expected_head, expected_tree, total, *, copy=None):
    assert g(source, 'rev-parse', 'HEAD', allow_stderr=True).decode().strip() == expected_head
    assert g(source, 'rev-parse', 'HEAD^{tree}', allow_stderr=True).decode().strip() == expected_tree
    assert g(source, 'write-tree', allow_stderr=True).decode().strip() == expected_tree
    assert g(source, 'status', '--porcelain=v1', allow_stderr=True) == b''
    rows = []
    for record in g(source, 'ls-tree', '-r', '-z', expected_head, allow_stderr=True).split(b'\0'):
        if not record: continue
        meta, name = record.split(b'\t', 1); mode, kind, blob = meta.decode().split(); name = name.decode()
        assert kind == 'blob' and mode in ('100644', '100755')
        remaining(); raw, actual_mode = regular(source / name)
        assert actual_mode == (0o755 if mode == '100755' else 0o644)
        assert sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == blob
        rows.append({'path': name, **pin(raw), 'git_blob': blob, 'git_mode': mode, 'mode': actual_mode})
        if copy is not None:
            path = copy / name; path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as stream: stream.write(raw)
            path.chmod(actual_mode)
    rows.sort(key=lambda row: row['path'])
    assert len(rows) == len({row['path'] for row in rows}) == 9324 and sum(row['bytes'] for row in rows) == total
    return {'head': expected_head, 'tree': expected_tree, 'files': rows}

def capture_private(source, expected_head, expected_tree, total, *, copy=None):
    assert g(source, 'rev-parse', 'HEAD', allow_stderr=True).decode().strip() == expected_head
    assert g(source, 'rev-parse', 'HEAD^{tree}', allow_stderr=True).decode().strip() == expected_tree
    assert g(source, 'write-tree', allow_stderr=True).decode().strip() == expected_tree
    assert g(source, 'status', '--porcelain=v1', allow_stderr=True) == b''
    rows = []
    for record in g(source, 'ls-tree', '-r', '-z', expected_head, allow_stderr=True).split(b'\0'):
        if not record: continue
        meta, name = record.split(b'\t', 1); mode, kind, blob = meta.decode().split(); name = name.decode()
        assert kind == 'blob' and mode in ('100644', '100755')
        remaining(); raw, actual_mode = regular(source / name)
        assert actual_mode == (0o500 if mode == '100755' else 0o400)
        assert sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == blob
        rows.append({'path': name, **pin(raw), 'git_blob': blob, 'git_mode': mode, 'mode': actual_mode})
        if copy is not None:
            path = copy / name; path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as stream: stream.write(raw)
            path.chmod(actual_mode)
    rows.sort(key=lambda row: row['path'])
    assert len(rows) == len({row['path'] for row in rows}) == 9324 and sum(row['bytes'] for row in rows) == total
    return {'head': expected_head, 'tree': expected_tree, 'files': rows}

def prepare_private_permissions(source, rows):
    # Only the newly created private copy is modified. Git logical modes remain
    # 100644/100755; the producer's source and original receipt stay unchanged.
    assert source == target and source.resolve(strict=True) == source
    for row in rows:
        remaining()
        path = source / row['path']
        raw, mode = regular(path)
        assert mode == row['mode'] and pin(raw) == {k: row[k] for k in ('bytes', 'sha256')}
        path.chmod(0o500 if row['git_mode'] == '100755' else 0o400)
    directories = 0
    for current, folders, files in os.walk(source, followlinks=False):
        remaining(); current = Path(current)
        if current == source: folders[:] = [n for n in folders if n != '.git']
        assert stat.S_ISDIR(current.lstat().st_mode) and not current.is_symlink()
        current.chmod(0o700); directories += 1
    return directories


def private_directory_inventory(source):
    rows = []
    for current, folders, files in os.walk(source, followlinks=False):
        remaining(); current = Path(current)
        if current == source: folders[:] = [n for n in folders if n != '.git']
        actual = current.lstat()
        assert stat.S_ISDIR(actual.st_mode) and not current.is_symlink() and stat.S_IMODE(actual.st_mode) == 0o700
        rows.append(current.relative_to(source).as_posix())
    return sorted(rows)


def metadata(source):
    value = {}
    for key in ('extensions.partialclone', 'remote.origin.promisor', 'remote.origin.partialclonefilter'):
        result = run(source, ['config', '--get', key]); assert result.returncode in (0, 1)
        value[key] = result.stdout.decode().strip() if result.returncode == 0 else None
    return value

def write_json(name,value):
    raw=(json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
    with (root/name).open('xb') as stream:stream.write(raw)
    return pin(raw)

def physical_inventory(source, names):
    actual=set()
    for current,folders,files in os.walk(source,followlinks=False):
        remaining();current=Path(current)
        if current==source:folders[:]=[n for n in folders if n!='.git']
        for n in folders:assert stat.S_ISDIR((current/n).lstat().st_mode) and not (current/n).is_symlink()
        for n in files:
            p=current/n;assert stat.S_ISREG(p.lstat().st_mode) and not p.is_symlink();actual.add(p.relative_to(source).as_posix())
    assert actual==set(names)

def environment_inventory(directory):
    assert directory.is_absolute() and directory.resolve(strict=True)==directory
    rows={}
    for current,folders,files in os.walk(directory,followlinks=False):
        remaining();current=Path(current)
        for name in sorted(set(folders+files)):
            path=current/name;rel=path.relative_to(directory).as_posix();s=path.lstat()
            physical=[s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
            if stat.S_ISLNK(s.st_mode):
                link=os.readlink(path);t=path.lstat();assert physical==[t.st_dev,t.st_ino,t.st_mode,t.st_nlink,t.st_size,t.st_mtime_ns,t.st_ctime_ns]
                rows[rel]={'kind':'symlink','target':link,'mode':stat.S_IMODE(s.st_mode),'physical':physical}
            elif stat.S_ISDIR(s.st_mode):
                rows[rel]={'kind':'directory','mode':stat.S_IMODE(s.st_mode)}
            else:
                raw,mode=regular(path);assert len(raw)<=512*1024*1024
                rows[rel]={'kind':'regular',**pin(raw),'mode':mode,'physical':physical}
    assert rows and len(rows)<=100000
    return rows

def semantic_environment(rows):
    return {k:{n:v for n,v in row.items() if n!='physical'} for k,row in rows.items()}

report={'schema':'hepta.audit.F4-default-private-input-preparation.v1','passed':False,'source':str(base),'target':str(target),'private_python':str(venv/'bin/python'),'head':head,'tree':tree,'parent':parent,'source_files':9324,'source_bytes':600290683,'preparation_budget_seconds':1800,'product_protocols_executed':False,'package_installation_executed':False,'all_history_available':False,'cleared_inherited_keys':cleared,'errors':[]}
owner=None
try:
    owner=WorkflowProcessOwner()
    mapraw,_=regular(original_map);assert pin(mapraw)=={'bytes':2755863,'sha256':'12c930a6aa6b6b246d0db49e246b5c68491218a5565352bcb88af7b57e45ab5d'}
    expected=json.loads(mapraw)
    base_raw=g(base,'cat-file','commit',head,allow_stderr=True)
    assert pin(base_raw)=={'bytes':881,'sha256':'29232598c318ad98f93c4f93f5ca1c5655bcc36877a185b5ca03c43a211d8c8a'}
    assert sha1(b'commit '+str(len(base_raw)).encode()+b'\0'+base_raw).hexdigest()==head
    headers=base_raw.split(b'\n\n',1)[0].splitlines()
    assert [x for x in headers if x.startswith(b'tree ')]==[('tree '+tree).encode()]
    assert [x for x in headers if x.startswith(b'parent ')]==[('parent '+parent).encode()]
    with (root/'COMMIT.raw').open('xb') as stream:stream.write(base_raw)
    base_index=regular(base/'.git/index')[0]
    before=capture(base,head,tree,600290683,copy=target);assert before==expected
    physical_inventory(base,[row['path'] for row in before['files']])
    report['base_before']=write_json('BASE-INPUTS-before.json',before)
    base_config=metadata(base)
    assert base_config['remote.origin.promisor']=='true' and base_config['remote.origin.partialclonefilter']=='blob:none'
    ordered=[];visiting=set()
    def visit(directory):
        directory=directory.resolve(strict=True)
        if directory in ordered:return
        assert directory not in visiting and directory.is_dir();visiting.add(directory)
        alternate=directory/'info/alternates'
        if alternate.exists():
            raw,_=regular(alternate)
            for line in raw.decode().splitlines():
                if line:
                    child=Path(line);visit(child if child.is_absolute() else directory/child)
        visiting.remove(directory);ordered.append(directory)
    base_git=Path(g(base,'rev-parse','--absolute-git-dir',allow_stderr=True).decode().strip())
    assert base_git==base/'.git';visit(base_git/'objects')
    g(target,'init','-q')
    with (target/'.git/objects/info/alternates').open('x') as stream:stream.write(''.join(str(path)+'\n' for path in ordered))
    for key,value in base_config.items():
        if value is not None:g(target,'config',key,value)
    g(target,'config','remote.origin.url','https://github.com/TrillionniumFoundation/Hepta.git')
    shallow=base_git/'shallow'
    if shallow.exists():
        raw,_=regular(shallow)
        with (target/'.git/shallow').open('xb') as stream:stream.write(raw)
        report['actual_source_shallow_copied']=pin(raw)
    g(target,'read-tree',head);g(target,'update-ref','HEAD',head)
    report['private_source_directories_prepared'] = prepare_private_permissions(target, before['files'])
    private_expected = dict(expected, files=[dict(row, mode=0o500 if row['git_mode']=='100755' else 0o400) for row in expected['files']])
    directories_before = private_directory_inventory(target)
    assert len(directories_before) == report['private_source_directories_prepared']
    target_before=capture_private(target,head,tree,600290683);assert target_before==private_expected
    physical_inventory(target,[row['path'] for row in target_before['files']])
    report['private_source_before']=write_json('INPUTS-before.json',target_before)
    assert g(target,'cat-file','commit',head)==base_raw and metadata(target)==base_config
    report['original_python_resolved_path']=str(original_python.resolve(strict=True))
    python_before,_=regular(original_python.resolve(strict=True));report['original_python_elf']=pin(python_before)
    vbefore=environment_inventory(original_venv)
    report['original_venv_before']=write_json('ORIGINAL-VENV-before.json',vbefore)
    shutil.copytree(original_venv,venv,symlinks=True)
    copied=environment_inventory(venv);assert semantic_environment(copied)==semantic_environment(vbefore)
    report['private_venv_before']=write_json('PRIVATE-VENV-before.json',copied)
    py=venv/'bin/python';assert py.resolve(strict=True)==original_python.resolve(strict=True) or regular(py.resolve(strict=True))[0]==python_before
    code="import sys,json,importlib.metadata,jsonschema; assert sys.version_info[:3]==(3,12,14); names=['setuptools','wheel','jsonschema']; print(json.dumps({'version':sys.version,'executable':sys.executable,'prefix':sys.prefix,'base_prefix':sys.base_prefix,'dependencies':{n:importlib.metadata.version(n) for n in names}}))"
    completed=subprocess.run([str(py),'-I','-B','-c',code],env=env,capture_output=True,timeout=remaining(),start_new_session=True)
    with (root/'environment.stdout').open('xb') as stream:stream.write(completed.stdout)
    with (root/'environment.stderr').open('xb') as stream:stream.write(completed.stderr)
    assert completed.returncode==0 and not completed.stderr
    identity=json.loads(completed.stdout);assert identity['prefix']==str(venv) and identity['dependencies']=={'setuptools':'78.1.1','wheel':'0.46.3','jsonschema':'4.26.0'}
    report['python_identity']=identity
    report['post_environment_process_owner']=owner.finish();assert report['post_environment_process_owner']['complete'] and report['post_environment_process_owner']['observed_echild'] and not report['post_environment_process_owner']['live_children_killed']
    vafter=environment_inventory(original_venv);private_after=environment_inventory(venv)
    assert vafter==vbefore and private_after==copied
    report['original_venv_after']=write_json('ORIGINAL-VENV-after.json',vafter)
    report['private_venv_after']=write_json('PRIVATE-VENV-after.json',private_after)
    assert regular(original_python.resolve(strict=True))[0]==python_before
    target_after=capture_private(target,head,tree,600290683);base_after=capture(base,head,tree,600290683)
    assert target_after==target_before==private_expected and before==base_after==expected
    assert private_directory_inventory(target)==directories_before
    report['private_source_permissions']={'files':'0400 / 0500','directories':'0700','directories_unchanged':True,'original_source_permissions_unchanged':True}
    physical_inventory(base,[row['path'] for row in base_after['files']]);physical_inventory(target,[row['path'] for row in target_after['files']])
    report['private_source_after']=write_json('INPUTS-after.json',target_after)
    report['base_after']=write_json('BASE-INPUTS-after.json',base_after)
    assert regular(original_map)[0]==mapraw and g(base,'cat-file','commit',head,allow_stderr=True)==g(target,'cat-file','commit',head)==base_raw
    assert metadata(base)==base_config==metadata(target)
    report['base_index_before']=pin(base_index);report['base_index_after']=pin(regular(base/'.git/index')[0]);report['base_raw_index_equal_observation']=report['base_index_before']==report['base_index_after']
    report['active_staged_tree_and_all_source_bytes_modes_unchanged']=True
    report['git_metadata']=base_config;report['dependency_first_object_directories']=[str(path) for path in ordered]
    report['original_venv_and_private_copy_unchanged']=True
    remaining();report['passed']=True
except BaseException:
    report['errors'].append(traceback.format_exc())
finally:
    report['terminal_process_owner']=owner.finish() if owner else {'complete':False,'observed_echild':False}
    cleanup=report['terminal_process_owner'];report['elapsed_seconds']=time.monotonic()-started
    report['passed']=bool(report['passed'] and not report['errors'] and cleanup['complete'] and cleanup['observed_echild'] and not cleanup.get('live_children_killed') and report['elapsed_seconds']<=1800)
    report['git_stderr_observations']=warnings
    result_pin=write_json('PREPARATION.json',report)
    print(json.dumps({'passed':report['passed'],'output':str(root),'result':result_pin}),flush=True)
raise SystemExit(0 if report['passed'] else 1)
