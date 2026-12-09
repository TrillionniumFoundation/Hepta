from pathlib import Path
from hashlib import sha1, sha256
import ctypes, io, json, os, re, signal, stat, subprocess, sys, tarfile, time, traceback

def require(value, message):
    if not value:
        raise ValueError(message)

def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}

def stamp(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_size,
            s.st_mtime_ns, s.st_ctime_ns, s.st_uid, s.st_gid)

def tick():
    require(time.monotonic() <= deadline, 'original component preparation budget exceeded')

def safe(name):
    return (type(name) is str and name and not name.startswith('/') and
            all(x not in ('', '.', '..', '.git', '__pycache__') for x in name.split('/')))

def read(path, expected=None, maximum=64 << 20):
    path = Path(path)
    for parent in (path.parent, *path.parent.parents):
        require(stat.S_ISDIR(parent.lstat().st_mode), 'non-directory input parent: ' + str(parent))
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_uid == os.getuid()
            and 0 <= before.st_size <= maximum, 'non-owned regular input: ' + str(path))
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        opened = os.fstat(fd)
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            raw = stream.read(maximum + 1)
        after = os.fstat(fd)
    finally:
        os.close(fd)
    require(stamp(before) == stamp(opened) == stamp(after) == stamp(path.lstat()) and
            len(raw) == before.st_size, 'input changed during complete read: ' + str(path))
    if expected is not None:
        require(pin(raw) == expected, 'complete bytes differ: ' + str(path))
    return raw, stamp(before)

def write(path, raw, mode=0o600):
    path = Path(path)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)
    path.chmod(mode)
    observed, physical = read(path)
    require(observed == raw and stat.S_IMODE(physical[2]) == mode, 'new write differs')
    return {'path': str(path), **pin(raw), 'mode': mode}

def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()

def physical_names(root):
    names = []
    for here, dirs, files in os.walk(root, followlinks=False):
        here = Path(here)
        if here == root and '.git' in dirs:
            dirs.remove('.git')
        for name in dirs:
            s = (here / name).lstat()
            require(stat.S_ISDIR(s.st_mode) and s.st_uid == os.getuid(), 'source directory differs')
        for name in files:
            relative = (here / name).relative_to(root).as_posix()
            require(safe(relative), 'source member domain differs')
            names.append(relative)
    require(len(names) == len(set(names)) <= 10000, 'source member cardinality differs')
    return sorted(names)

def capture(root, expected):
    require(physical_names(root) == sorted(expected), 'complete physical source domain differs')
    rows, physical = [], {}
    for name in sorted(expected):
        tick()
        row = expected[name]
        raw, held = read(root / name, {k: row[k] for k in ('bytes', 'sha256')})
        mode = stat.S_IMODE(held[2])
        require(mode == row['mode'] and mode in (0o644, 0o755), 'source mode differs: ' + name)
        actual = {'path': name, **pin(raw), 'mode': mode,
                  'git_mode': '100755' if mode == 0o755 else '100644',
                  'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}
        require(all(actual[k] == row[k] for k in actual), 'source blob differs: ' + name)
        rows.append(actual)
        physical[name] = held
    require(physical_names(root) == sorted(expected), 'source domain changed at terminal read')
    return rows, physical

def strict_owner(row):
    return (row.get('complete') is True and row.get('observed_echild') is True and
            not row.get('errors') and not row.get('live_children_killed') and
            not row.get('remaining_direct_children') and
            row.get('external_operator_unit_cleanup_required') is False)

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

def run_owned_workflow_step(owner, command, *, cwd, env, stdout, stderr, deadline, row):
    child = None
    try:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise subprocess.TimeoutExpired(command, 0)
        child = subprocess.Popen(command, cwd=cwd, env=env, stdout=stdout, stderr=stderr,
                                 start_new_session=True)
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise subprocess.TimeoutExpired(command, 0)
        child.wait(timeout=remaining)
        assert time.monotonic() <= deadline, 'phase completed after the original deadline'
    except BaseException as error:
        row['timed_out'] = isinstance(error, subprocess.TimeoutExpired)
        row['process_error'] = type(error).__name__ + ': ' + str(error)
        raise
    finally:
        cleanup = owner.finish(child)
        row['process_ownership'] = cleanup
        row['exit_code'] = None if child is None else child.returncode
        if not cleanup['complete']:
            raise RuntimeError('owned descendant cleanup unconfirmed; operator unit cleanup required')
    assert not cleanup['live_children_killed'], 'phase leader exited with live descendants'
    assert child.returncode == 0, 'phase failed with exit %s' % child.returncode

def tree(rows):
    root = {}
    for name, row in rows.items():
        require(type(name) is str and not name.startswith('/') and
                all(p not in ('', '.', '..') for p in name.split('/')), 'Git path domain differs')
        d = root
        parts = name.split('/')
        for part in parts[:-1]:
            d = d.setdefault(part, {})
            require(type(d) is dict, 'Git path overlaps a file')
        require(parts[-1] not in d and row['git_mode'] in ('100644', '100755') and
                re.fullmatch('[0-9a-f]{40}', row['git_blob']), 'duplicate or invalid Git leaf')
        d[parts[-1]] = (row['git_mode'], row['git_blob'])
    def descend(d):
        pieces = []
        for name, item in sorted(d.items(), key=lambda kv: (kv[0] + ('/' if isinstance(kv[1], dict) else '')).encode()):
            mode, blob = ('40000', descend(item)) if isinstance(item, dict) else item
            pieces.append(mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(blob))
        raw = b''.join(pieces)
        return sha1(b'tree ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    return descend(root)

STEM = '/home/qian-qi/hia-audit-96e358051fdd-backend-integrated-catalog-schema-v1'
BASE = Path('/home/qian-qi/hia-audit-96e358051fdd-backend-S6-private-Git-v2/source')
PREPARED = Path('/home/qian-qi/hia-audit-96e358051fdd-backend-integrated-catalog-schema-v1-prepared')
SOURCE = PREPARED / 'source'
ARCHIVES = {'SOURCE-BODIES.tar.xz': {'bytes': 531464, 'sha256': 'abe7229576af5583a13f5ec03bdd5d4b29e466e6fd4a5e58b81be4f059201fe5'}, 'SOURCE-MAPS.tar.xz': {'bytes': 647744, 'sha256': '228dca9f4f2223ec42034aa6fe08c9286505300cc867949268f05edbc2735a61'}}
EXPECTED = {'bytes': 610804913, 'cold_qualified': False, 'count': 9439, 'generation_completed': False, 'git_checkout': False, 'tree': '1b5e802d9f897b9ed8f4be2e99a72e0b77f7cbec', 'worker_qualified': False}
CATALOG = {'bytes': 234463, 'git_blob': 'e155fee109af704d963bd59acc83a229dd339680', 'git_mode': '100644', 'mode': 420, 'path': 'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json', 'sha256': 'b15a2a2a6019c1efc0acf631e73f35d07414237d20d1d75422eeca9c87903846'}
S6_TREE = '4713bf94d2d44a323e34d446aff605441c85f210'
F6_TREE = 'ea319e286ff3cd5c87820136606ae92d5346ce2f'
F6_API = '85d684b9f79759e60050225c2cac343f2572b519'
S6_HEAD = '4eb0ef02608b1c0bb5fb8069da6ed39d317eb8d2'

held_inputs = {}
def held(path, expected=None):
    raw, physical = read(path, expected)
    old = held_inputs.setdefault(str(path), (raw, physical))
    require(old == (raw, physical), 'fixed input changed: ' + str(path))
    return raw

def load_inputs():
    bodies = {}
    for name, wanted in ARCHIVES.items():
        raw = held(Path(STEM + '-' + name), wanted)
        require(len(raw) < 1 << 20, 'input archive size bound')
        with tarfile.open(fileobj=io.BytesIO(raw), mode='r:xz') as archive:
            members = archive.getmembers()
            require(len(members) == (90 if name == 'SOURCE-BODIES.tar.xz' else 6), 'archive cardinality')
            require(len({m.name for m in members}) == len(members), 'duplicate archive member')
            require(sum(m.size for m in members) <= 32 << 20, 'archive expanded bound')
            for m in members:
                require(m.isfile() and safe(m.name) and m.mode == 0o600 and 0 <= m.size <= 16 << 20,
                        'archive member domain')
                require(m.name not in bodies, 'archive sets overlap')
                body = archive.extractfile(m).read()
                require(len(body) == m.size, 'archive member extent')
                bodies[m.name] = body
    manifest = json.loads(bodies['MANIFEST.json'])
    s6_doc = json.loads(bodies['BASE-S6-INPUTS.original.json'])
    f6_doc = json.loads(bodies['BASE-F6-FULL-FILES.original.json'])
    current_doc = json.loads(bodies['EXPECTED-MERGED-MAP.json'])
    s6, f6, current = ({r['path']: r for r in x['files']} for x in (s6_doc, f6_doc, current_doc))
    require(len(s6) == len(s6_doc['files']) == len(f6) == len(f6_doc['files']) == 9375, 'base complete counts')
    require(len(current) == len(current_doc['files']) == EXPECTED['count'] == 9439, 'current complete count')
    require(tree(s6) == S6_TREE == s6_doc['tree'] and s6_doc['head'] == S6_HEAD, 'complete S6 map')
    require(tree(f6) == F6_TREE == f6_doc['tree'] and f6_doc['base'] == S6_HEAD, 'complete F6 map')
    require(tree(current) == current_doc['tree'] == EXPECTED['tree'], 'complete current logical tree')
    require(sum(r['bytes'] for r in current.values()) == current_doc['bytes'] == EXPECTED['bytes'], 'current byte sum')
    require(sha1(b'commit ' + str(len(bodies['BASE-S6-COMMIT.raw'])).encode() + b'\0' +
                 bodies['BASE-S6-COMMIT.raw']).hexdigest() == S6_HEAD, 'S6 raw commit identity')
    require(sha1(b'commit ' + str(len(bodies['BASE-PRIVATE-F6-COMMIT.raw'])).encode() + b'\0' +
                 bodies['BASE-PRIVATE-F6-COMMIT.raw']).hexdigest() ==
                 '63556a782010db777c3eca52e8484701366f7348', 'private F6 raw identity')
    api = json.loads(bodies['PUBLIC-F6-API-COMMIT.original.json'])
    require(api['sha'] == F6_API and api['tree']['sha'] == F6_TREE and
            [r['sha'] for r in api['parents']] == [S6_HEAD], 'actual published F6 API identity')
    require(len(manifest['derived']) == 4 and len(manifest['overlay']) == 85, 'explicit layer counts')
    selected = {}
    for group, target in ((manifest['derived'], f6), (manifest['overlay'], current)):
        for item in group:
            name = item['path']; raw = bodies[item['archive_path']]
            expected = target[name]
            require(safe(name) and name not in selected and all(item[k] == expected[k] for k in expected), 'layer identity')
            require(pin(raw) == {k: expected[k] for k in ('bytes', 'sha256')}, 'layer complete bytes')
            require(sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == expected['git_blob'], 'layer Git blob')
            selected[name] = raw
    require({x['path'] for x in manifest['derived']} == {n for n in f6 if f6[n] != s6[n]}, 'complete derived delta')
    require({x['path'] for x in manifest['overlay']} == {n for n in current if current[n] != f6.get(n)}, 'complete integrated delta')
    expected_members = {'MANIFEST.json', 'BASE-S6-INPUTS.original.json', 'BASE-F6-FULL-FILES.original.json',
                        'EXPECTED-MERGED-MAP.json', 'BASE-S6-COMMIT.raw', 'BASE-PRIVATE-F6-COMMIT.raw',
                        'PUBLIC-F6-API-COMMIT.original.json'} | {x['archive_path'] for x in manifest['derived'] + manifest['overlay']}
    require(set(bodies) == expected_members, 'complete payload member set')
    return s6, f6, current, selected, bodies

def seal_inputs():
    for name, (raw, physical) in held_inputs.items():
        actual, observed = read(Path(name), pin(raw))
        require(actual == raw and observed == physical, 'input terminal drift: ' + name)

def output_json(name, value):
    return write(OUT / name, encoded(value))

def owner_ok(row):
    return strict_owner(row) and not row.get('interrupted_signals')

def observe_tree(root):
    rows, physical = [], {}
    names = physical_names(root)
    for name in names:
        tick(); raw, held_stat = read(root / name)
        mode = stat.S_IMODE(held_stat[2])
        require(mode in (0o644, 0o755), 'source mode domain')
        rows.append({'path': name, **pin(raw), 'mode': mode,
                     'git_mode': '100755' if mode == 0o755 else '100644',
                     'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()})
        physical[name] = held_stat
    require(physical_names(root) == names, 'terminal source enumeration drift')
    return rows, physical

BUDGET = 1200
OUT = Path('/home/qian-qi/hia-audit-96e358051fdd-backend-integrated-catalog-schema-v1-author')
PREPARATION_PIN = {'bytes': 2644, 'sha256': 'b7f6d8a397ccbfa6748e53e3745e873bf871df23d64d8128a56c014b4f0e3336'}
PREPARATION_AUTHORITY_PIN = {'bytes': 732, 'sha256': '9eb1eeda0b40c23318d871b90591bff57db9bc073d5cce57653498b313c2f544'}
START = time.monotonic()
deadline = START + BUDGET
ALLOWED = frozenset(('docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json',
                     'docs/HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json',
                     'examples/hia_bootstrap/agent_schema.hepta',
                     'examples/hia_bootstrap/agent_response_schema.hepta',
                     'examples/hia_bootstrap/agent_verify_response_schema.hepta',
                     'examples/hia_bootstrap/agent_payload_schema.hepta',
                     'examples/hia_bootstrap/agent_plan_schema.hepta'))

def main():
    require(PREPARATION_PIN['bytes'] > 0 and PREPARATION_AUTHORITY_PIN['bytes'] > 0, 'template is not launchable')
    require(len(sys.argv) == 2 and re.fullmatch('[0-9a-f]{64}', sys.argv[1]), 'fixed self pin required')
    me = Path(__file__); own_raw, _ = read(me)
    require(sha256(own_raw).hexdigest() == sys.argv[1], 'observer self bytes')
    held(me, pin(own_raw))
    os.umask(0o077)
    OUT.mkdir(mode=0o700, exist_ok=False)
    tmp = OUT / 'tmp'; tmp.mkdir(mode=0o700)
    owner = WorkflowProcessOwner()
    result = {'schema': 'hepta.audit.integrated-catalog-and-five-schema-author.v1', 'passed': False,
              'budget_seconds': BUDGET, 'commands': [], 'errors': [], 'source': str(SOURCE),
              'git_checkout': False, 'native_executions': 0, 'cold_qualified': False, 'worker_qualified': False,
              'expected_published_parent': F6_API, 'original_discovery_table_capacity_unchanged': 73728}
    current = None; before_physical = None
    try:
        s6, f6, current, selected, bodies = load_inputs()
        prep = json.loads(held(PREPARED / 'RESULT.json', PREPARATION_PIN))
        authority = json.loads(held(Path(STEM + '-PREPARE.AUTHORITY.raw.json'), PREPARATION_AUTHORITY_PIN))
        require(prep['passed'] is True and prep['source_tree'] == EXPECTED['tree'] and prep['source_count'] == 9439 and
                prep['source_bytes'] == EXPECTED['bytes'] and prep['base_source_unchanged'] is True and
                owner_ok(prep['owner_after_body']) and owner_ok(prep['owner_terminal']), 'actual complete preparation')
        require(authority['state'] == 'succeeded' and authority['exit_code'] == 0 and
                authority['output_complete'] and authority['output_durable'] and
                authority['terminal_publication_confirmed'] and not authority['timed_out'], 'actual preparation authority')
        before, before_physical = capture(SOURCE, current)
        result['source_before'] = output_json('SOURCE-before.json', {'files': before, 'physical': before_physical, 'tree': tree(current)})
        env = dict(os.environ)
        removed = sorted(k for k in env if k in ('PYTHONHOME', 'PYTHONPATH') or
                         (k.startswith('HEPTA_HIA_') and k.endswith('_MANIFEST')))
        for key in removed:
            env.pop(key, None)
        env.update(PYTHONDONTWRITEBYTECODE='1', TMPDIR=str(tmp))
        result['declared_environment'] = {'removed_keys': removed, 'PYTHONDONTWRITEBYTECODE': '1', 'TMPDIR': str(tmp)}
        environment_code = ('import sys,json,importlib.metadata,jsonschema;'
                            'print(json.dumps({"python":sys.version,"executable":sys.executable,'
                            '"jsonschema_version":importlib.metadata.version("jsonschema"),'
                            '"jsonschema_source":jsonschema.__file__},sort_keys=True))')
        calls = [('00-environment', ['/usr/bin/python3', '-I', '-B', '-c', environment_code], 30),
                 ('01-catalog', ['/usr/bin/python3', '-B', '-m', 'tools.generate_hia_agent_native_contract'], 120),
                 ('02-five-schemas', ['/usr/bin/python3', '-B', '-m', 'tools.generate_hia_agent_schema'], 120)]
        for label, argv, cap in calls:
            tick(); row = {'label': label, 'argv': argv, 'cwd': str(SOURCE), 'cap_seconds': cap,
                           'started_after_seconds': time.monotonic() - START}
            result['commands'].append(row)
            stdout_path, stderr_path = OUT / (label + '.stdout'), OUT / (label + '.stderr')
            began = time.monotonic()
            try:
                with stdout_path.open('xb') as stdout, stderr_path.open('xb') as stderr:
                    run_owned_workflow_step(owner, argv, cwd=SOURCE, env=env, stdout=stdout, stderr=stderr,
                                            deadline=min(deadline, time.monotonic() + cap), row=row)
                require(owner_ok(row['process_ownership']), 'phase owner not strict')
            finally:
                row['elapsed_seconds'] = time.monotonic() - began
                for key, path in (('stdout', stdout_path), ('stderr', stderr_path)):
                    if path.exists(): row[key] = {'path': str(path), **pin(read(path)[0])}
            if label == '01-catalog':
                actual_catalog, _ = read(SOURCE / CATALOG['path'], {k: CATALOG[k] for k in ('bytes', 'sha256')})
                require(actual_catalog == selected[CATALOG['path']], 'complete generated catalog differs from fixed Runtime catalog')
                schema_report = json.loads(read(SOURCE / 'docs/HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json')[0])
                require(schema_report['catalog_sha256'] == CATALOG['sha256'] and schema_report['tool_count'] == 11 and
                        schema_report['schema_count'] == 22 and all(x['passed'] is True for x in schema_report['checks']),
                        'original catalog schema checks incomplete')
                result['complete_catalog_matches_frozen_runtime'] = True
                result['catalog_schema_report'] = schema_report
        capacities = []
        for name in sorted(x for x in ALLOWED if x.endswith('.hepta')):
            body, _ = read(SOURCE / name)
            lines = body.decode('utf-8').splitlines()
            require(lines[0].startswith('hia-asm.v1 hepta.hia.program.v8 '), 'actual canonical assembly header')
            functions = sum(x.startswith('fn ') for x in lines)
            blocks = sum(x.startswith('block ') for x in lines)
            assignments = sum(x.startswith('  ') and ' = ' in x for x in lines)
            terminators = sum(x.startswith('  ') and ' = ' not in x for x in lines)
            require(terminators == blocks, 'canonical one terminator per block extent')
            capacity = {'path': name, **pin(body), 'functions': functions, 'blocks': blocks,
                        'assignment_instructions': assignments, 'terminators': terminators,
                        'functions_limit': 128, 'blocks_limit': 1536, 'assignment_instructions_limit': 8192,
                        'semantic_or_native_compilation_accepted': False}
            capacity['within_original_scalar_capacities'] = functions <= 128 and blocks <= 1536 and assignments <= 8192
            capacities.append(capacity)
        result['five_schema_capacity_observations'] = capacities
        require(len(capacities) == 5 and all(x['within_original_scalar_capacities'] for x in capacities), 'original scalar capacity exceeded')
        result['body_completed'] = True
    except BaseException as error:
        result['errors'].append({'error': type(error).__name__ + ': ' + str(error), 'traceback': traceback.format_exc()})
    finally:
        result['owner_after_body'] = owner.finish()
        if current is not None and before_physical is not None:
            try:
                after, after_physical = observe_tree(SOURCE)
                after_map = {x['path']: x for x in after}
                require(set(after_map) == set(current), 'source member set changed')
                changed = [name for name in sorted(current) if current[name] != after_map[name]]
                require(set(changed) <= ALLOWED, 'unexpected source byte or mode change')
                require(all(after_physical[n] == before_physical[n] for n in current if n not in ALLOWED),
                        'non-generated source physical identity changed')
                result['source_after'] = output_json('SOURCE-after.json', {'files': after, 'physical': after_physical, 'tree': tree(after_map)})
                result['changed_paths'] = changed
                result['source_after_tree'] = tree(after_map)
                result['complete_terminal_source_seal'] = True
                for name in sorted(ALLOWED):
                    body, _ = read(SOURCE / name)
                    write(OUT / 'generated-source' / name, body)
            except BaseException as error:
                result['errors'].append({'source_terminal_error': type(error).__name__ + ': ' + str(error)})
        try:
            seal_inputs(); result['inputs_unchanged'] = True
        except BaseException as error:
            result['errors'].append({'input_terminal_error': type(error).__name__ + ': ' + str(error)})
        result['owner_terminal'] = owner.finish()
        result['elapsed_seconds'] = time.monotonic() - START
        result['passed'] = bool(result.get('body_completed') and result.get('complete_terminal_source_seal') and
                                result.get('inputs_unchanged') and not result['errors'] and result['elapsed_seconds'] <= BUDGET and
                                owner_ok(result['owner_after_body']) and owner_ok(result['owner_terminal']))
        output_json('RESULT.json', result)
        print(json.dumps(result, sort_keys=True), flush=True)
    return 0 if result['passed'] else 1

if __name__ == '__main__':
    raise SystemExit(main())
