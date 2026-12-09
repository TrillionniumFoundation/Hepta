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


import struct, zlib

NEW_STEM = '/home/qian-qi/hia-audit-96e358051fdd-backend-coordinator-native-source-author-v3'
CATALOG_SOURCE = SOURCE
CATALOG_OUT = Path(STEM + '-author')
NEW_PREPARED = Path(NEW_STEM + '-prepared')
SOURCE = NEW_PREPARED / 'source'
ROOTS = NEW_PREPARED / 'original-roots'
CURRENT_EXPECTED = {'count': 9445, 'bytes': 610833594,
                    'tree': '77e47b02081cfc9a0af36f1bc0f876bc8eb6b144'}
CATALOG_SOURCE_PIN = {'bytes': 4757221, 'sha256': '9b56dc6bb9c8bbb57fdfd47dd004d9261abd7fb7a1c6dffa993eabbba00a2758'}
CATALOG_RESULT_PIN = {'bytes': 21809, 'sha256': '55910bb5e4fd53891c55c6fc60e0aa231edf57fdbfd34d01fd840e989a3e40cb'}
CATALOG_AUTHORITY_PIN = {'bytes': 734, 'sha256': '586d1af3d121f12d3c6ce915c31d713f2e2c12b0ffa29f4a693d4ffe58f1b22e'}
NEW_INPUT_PIN = {'bytes': 672088, 'sha256': '4e0b8fc5e54e313289325e24db3e3abb2e42d8158d7576fc3a9be3fa82ab2e41'}
ROOTS_ARCHIVE_PIN = {'bytes': 205572, 'sha256': '5969169b0162820f7af7fbb99b10e87942873ff52e52fae5f751080bbaf248b9'}
CURRENT_AUTHORITY = {'bytes': 116047, 'sha256': '3076f562ab2eddb4312a4f37723c43dc6483a816af084cb336c0ea8ae0af221e'}
CARRIER = '10d5d035788cf61cad9db5cb83063d4d0e777fa7'
CARRIER_TREE = 'c4f2d17e55d1aba5a76bd28d264382873a704843'
CARRIER_PARENT = '5622dafbcfa10ad0c6f99214994ee7dcf71523e0'
ROOT_NAMES = ('hia-seed-assembly', 'hia-seed-projector', 'hia-seed-backend',
              'hia-seed-filter-pack', 'hia-cold-qualification-driver',
              'hia-independent-subprocess', 'hia-cold-process-owner')

def object_id(kind, raw):
    return sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()

def closed_archive(path, expected, count, expanded_bound):
    raw = held(path, expected)
    require(stat.S_IMODE(Path(path).lstat().st_mode) == 0o600, 'fixed archive mode differs')
    result = {}
    with tarfile.open(fileobj=io.BytesIO(raw), mode='r:xz') as archive:
        entries = archive.getmembers()
        require(len(entries) == count and len({m.name for m in entries}) == count and
                sum(m.size for m in entries) <= expanded_bound, 'fixed archive extent differs')
        for entry in entries:
            require(entry.isfile() and safe(entry.name) and entry.mode in (0o500, 0o600) and
                    0 <= entry.size <= 16 << 20, 'fixed archive member type or mode differs')
            body = archive.extractfile(entry).read()
            require(len(body) == entry.size, 'fixed archive member extent differs')
            result[entry.name] = body
    manifest = json.loads(result['MANIFEST.json'])
    records = manifest['files']
    require(len(records) == count - 1 and len({r['path'] for r in records}) == count - 1 and
            {r['path'] for r in records} == set(result) - {'MANIFEST.json'}, 'fixed archive manifest domain differs')
    for row in records:
        require(pin(result[row['path']]) == {k: row[k] for k in ('bytes', 'sha256')}, 'fixed archive complete member bytes differ')
    return result

def raw_tree_entries(raw):
    rows = []; offset = 0
    while offset < len(raw):
        end = raw.index(b'\0', offset)
        mode, name = raw[offset:end].split(b' ', 1)
        require(mode in (b'40000', b'100644', b'100755') and name and b'/' not in name and
                end + 21 <= len(raw), 'complete Git tree entry shape differs')
        rows.append({'mode': mode.decode(), 'path': name.decode('utf-8'),
                     'sha': raw[end + 1:end + 21].hex()})
        offset = end + 21
    require(offset == len(raw) and len({r['path'] for r in rows}) == len(rows), 'complete Git tree extent differs')
    require(rows == sorted(rows, key=lambda r: (r['path'] + ('/' if r['mode'] == '40000' else '')).encode()),
            'complete Git tree entry order differs')
    return rows

def validate_root_package(bodies):
    spec = json.loads(bodies['RESTORATION.json'])
    require(spec['carrier'] == CARRIER and spec['carrier_parent'] == CARRIER_PARENT and
            spec['carrier_tree'] == CARRIER_TREE and spec['public_F6'] == F6_API, 'root carrier identities differ')
    commits = {}
    for row in spec['raw_commits']:
        raw = bodies[row['path']]
        require(pin(raw) == {k: row[k] for k in ('bytes','sha256')} and
                object_id('commit', raw) == row['git_commit'], 'complete raw commit differs')
        commits[row['git_commit']] = raw
    require(set(commits) == {CARRIER, CARRIER_PARENT, F6_API}, 'root commit domain differs')
    require(commits[CARRIER].split(b'\n\n', 1)[0].splitlines()[:2] ==
            [b'tree ' + CARRIER_TREE.encode(), b'parent ' + CARRIER_PARENT.encode()], 'carrier ancestry differs')
    require([r for r in commits[CARRIER].split(b'\n\n', 1)[0].splitlines() if r.startswith(b'parent ')] ==
            [b'parent ' + CARRIER_PARENT.encode()], 'carrier sole parent differs')
    require(commits[F6_API].split(b'\n\n', 1)[0].splitlines()[:2] ==
            [b'tree ' + F6_TREE.encode(), b'parent ' + S6_HEAD.encode()] and
            [r for r in commits[F6_API].split(b'\n\n', 1)[0].splitlines() if r.startswith(b'parent ')] ==
            [b'parent ' + S6_HEAD.encode()], 'published F6 raw parent/tree differs')
    trees = spec['trees']
    require(len(trees) == 5 and trees[0]['oid'] == CARRIER_TREE and
            [t['selected'] for t in trees] == ['native', 'bootstrap', 'linux-x86_64', 'bin', None], 'root tree chain differs')
    parsed = []
    for row in trees:
        raw = bodies['provenance/trees/' + row['oid'] + '.raw']
        require(pin(raw) == {k: row[k] for k in ('bytes','sha256')} and
                object_id('tree', raw) == row['oid'], 'root complete tree object differs')
        parsed.append(raw_tree_entries(raw))
    for i in range(4):
        edge = [e for e in parsed[i] if e['path'] == trees[i]['selected']]
        require(edge == [{'mode': '40000', 'path': trees[i]['selected'], 'sha': trees[i + 1]['oid']}],
                'root exact tree membership differs')
    roots = spec['roots']
    require(tuple(r['name'] for r in roots) == ROOT_NAMES and sum(r['bytes'] for r in roots) == 3678177,
            'seven original root inventory differs')
    prior = json.loads(bodies['provenance/receipts/original-roots.json'])
    custody = json.loads(bodies['provenance/receipts/custody.json'])
    require([r['name'] for r in prior['bootstrap']] == list(ROOT_NAMES), 'original seven-root receipt domain differs')
    for row, old in zip(roots, prior['bootstrap']):
        raw = bodies['bin/' + row['name']]
        require(pin(raw) == {k: row[k] for k in ('bytes','sha256')} ==
                {k: old[k] for k in ('bytes','sha256')} and object_id('blob', raw) == row['git_blob'],
                'original root complete bytes or receipt differ')
        require([r for r in parsed[-1] if r['path'] == row['name']] ==
                [{'mode': '100755', 'path': row['name'], 'sha': row['git_blob']}], 'original root Git blob membership differs')
    return roots, commits

def load_current_inputs():
    s6, f6, initial, selected, original = load_inputs()
    terminal = json.loads(held(CATALOG_OUT / 'SOURCE-after.json', CATALOG_SOURCE_PIN))
    catalog = {r['path']: r for r in terminal['files']}
    require(len(catalog) == len(terminal['files']) == 9439 and sum(r['bytes'] for r in catalog.values()) == 610805198 and
            tree(catalog) == terminal['tree'] == 'ab5522ea4e99aa282c3868a09b43eb7fb7a1f3b3', 'actual catalog complete map differs')
    report = json.loads(held(CATALOG_OUT / 'RESULT.json', CATALOG_RESULT_PIN))
    authority = json.loads(held(Path(STEM + '-AUTHOR.AUTHORITY.raw.json'), CATALOG_AUTHORITY_PIN))
    require(report['passed'] is True and report['complete_terminal_source_seal'] and report['inputs_unchanged'] and
            report['source_after_tree'] == terminal['tree'] and len(report['commands']) == 3 and
            all(c['exit_code'] == 0 and owner_ok(c['process_ownership']) for c in report['commands']) and
            owner_ok(report['owner_after_body']) and owner_ok(report['owner_terminal']), 'catalog author did not fully complete')
    require(authority['job_id'] == '1a25c15bfa0-e37d-24285' and authority['state'] == 'succeeded' and authority['exit_code'] == 0 and
            authority['output_complete'] and authority['output_durable'] and authority['terminal_publication_confirmed'] and
            not authority['timed_out'], 'catalog real terminal authority differs')
    payload = closed_archive(Path(NEW_STEM + '.INPUTS.tar.xz'), NEW_INPUT_PIN, 13, 4 << 20)
    logical = json.loads(payload['EXPECTED-SOURCE-MAP.json'])
    current = {r['path']: r for r in logical['files']}
    require(len(current) == len(logical['files']) == CURRENT_EXPECTED['count'] and
            sum(r['bytes'] for r in current.values()) == CURRENT_EXPECTED['bytes'] and
            tree(current) == logical['tree'] == CURRENT_EXPECTED['tree'], 'new complete source map differs')
    overlay = json.loads(payload['OVERLAY.json'])
    require(overlay['base_source_after'] == CATALOG_SOURCE_PIN and overlay['base_tree'] == terminal['tree'] and
            overlay['changes'] == 2 and overlay['additions'] == 6 and len(overlay['files']) == 8, 'new explicit overlay domain differs')
    overlay_bytes = {}
    reproduced = dict(catalog)
    for row in overlay['files']:
        name = row['path']; raw = payload[row['archive_path']]
        require(name not in overlay_bytes and row['prior'] == catalog.get(name) and
                pin(raw) == {k: row[k] for k in ('bytes','sha256')} and object_id('blob', raw) == row['git_blob'],
                'new overlay identity differs')
        reproduced[name] = {k: row[k] for k in ('path','bytes','sha256','mode','git_mode','git_blob')}
        overlay_bytes[name] = raw
    require(reproduced == current and set(overlay_bytes) == {n for n in current if current[n] != catalog.get(n)},
            'complete overlay forward relation differs')
    roots_body = closed_archive(Path(NEW_STEM + '.ORIGINAL-SEVEN-ROOTS.tar.xz'), ROOTS_ARCHIVE_PIN, 20, 4 << 20)
    roots, commits = validate_root_package(roots_body)
    return {'s6': s6, 'f6': f6, 'original': original, 'selected': selected,
            'catalog': catalog, 'catalog_physical': terminal['physical'], 'current': current,
            'payload': payload, 'overlay': overlay_bytes, 'roots_body': roots_body,
            'roots': roots, 'commits': commits,
            'expectations': json.loads(payload['EXECUTION-EXPECTATIONS.json'])}

def preparation_environment(tmp):
    return {'PATH': '/usr/bin:/bin', 'LANG': 'C', 'LC_ALL': 'C',
            'PYTHONDONTWRITEBYTECODE': '1', 'TMPDIR': str(tmp),
            'GIT_CONFIG_GLOBAL': '/dev/null', 'GIT_CONFIG_SYSTEM': '/dev/null', 'GIT_CONFIG_NOSYSTEM': '1',
            'GIT_NO_LAZY_FETCH': '1', 'GIT_NO_REPLACE_OBJECTS': '1', 'GIT_OPTIONAL_LOCKS': '0',
            'GIT_TERMINAL_PROMPT': '0', 'GIT_CONFIG_COUNT': '2',
            'GIT_CONFIG_KEY_0': 'maintenance.autoDetach', 'GIT_CONFIG_VALUE_0': 'false',
            'GIT_CONFIG_KEY_1': 'gc.autoDetach', 'GIT_CONFIG_VALUE_1': 'false'}

def command(owner, result, label, argv, cap, env, cwd=SOURCE):
    require(re.fullmatch('[A-Za-z0-9_-]+', label), 'fixed command label differs')
    tick(); row = {'label': label, 'argv': argv, 'cwd': str(cwd), 'cap_seconds': cap,
                   'started_after_seconds': time.monotonic() - START}
    result['commands'].append(row)
    stdout_path, stderr_path = OUT / (label + '.stdout'), OUT / (label + '.stderr')
    began = time.monotonic()
    try:
        with stdout_path.open('xb') as stdout, stderr_path.open('xb') as stderr:
            run_owned_workflow_step(owner, argv, cwd=cwd, env=env, stdout=stdout, stderr=stderr,
                                    deadline=min(deadline, time.monotonic() + cap), row=row)
        require(owner_ok(row['process_ownership']), 'command owner not strict')
    finally:
        row['elapsed_seconds'] = time.monotonic() - began
        for key, path in (('stdout', stdout_path), ('stderr', stderr_path)):
            if path.exists(): row[key] = {'path': str(path), **pin(read(path)[0])}
    return read(stdout_path)[0]

def git_small_seal(root):
    git = root / '.git'
    names = ['HEAD', 'config', 'index', 'shallow', 'refs/heads/development']
    require(not (git / 'objects/info/alternates').exists() and not (git / 'objects/info/http-alternates').exists(),
            'private Git objects must have no alternates')
    require(not list((git / 'objects').rglob('*.promisor')), 'private Git objects must be complete without promisor packs')
    return {name: {'pin': pin(raw), 'physical': list(physical)}
            for name in names for raw, physical in [read(git / name)]}

def checked_preparation(expected, authority_expected):
    require(expected['bytes'] > 0 and authority_expected['bytes'] > 0, 'unbound preparation template')
    report = json.loads(held(NEW_PREPARED / 'RESULT.json', expected))
    authority = json.loads(held(Path(NEW_STEM + '.PREPARE.AUTHORITY.raw.json'), authority_expected))
    require(report['passed'] is True and report['source_count'] == 9445 and
            report['source_bytes'] == CURRENT_EXPECTED['bytes'] and report['source_tree'] == CURRENT_EXPECTED['tree'] and
            report['catalog_source_unchanged'] and report['base_source_unchanged'] and report['inputs_unchanged'] and
            report['objects_complete'] and report['original_seven_roots_complete'] and
            owner_ok(report['owner_after_body']) and owner_ok(report['owner_terminal']) and
            all(r['exit_code'] == 0 and owner_ok(r['process_ownership']) for r in report['commands']),
            'actual private source preparation incomplete')
    require(authority['state'] == 'succeeded' and authority['exit_code'] == 0 and authority['output_complete'] and
            authority['output_durable'] and authority['terminal_publication_confirmed'] and not authority['timed_out'],
            'preparation authoritative terminal incomplete')
    require(git_small_seal(SOURCE) == report['git_small_seal'], 'private original Git metadata changed')
    complete = json.loads(held(Path(report['source_complete']['path']),
                              {k: report['source_complete'][k] for k in ('bytes','sha256')}))
    require(complete['tree'] == CURRENT_EXPECTED['tree'] and complete['git_head'] == F6_API and
            complete['git_tree'] == F6_TREE and len(complete['files']) == 9445, 'actual prepared complete source map differs')
    report['_source_physical'] = complete['physical']
    objects = json.loads(held(Path(report['objects_manifest']['path']),
                             {k: report['objects_manifest'][k] for k in ('bytes','sha256')}))
    require(objects['complete_content_readback'] is True, 'actual full object readback absent')
    report['_objects'] = objects['files']
    verify_git_snapshot(report['_objects'])
    return report

def verify_git_snapshot(rows):
    require(type(rows) is list and len(rows) == len({r['oid'] for r in rows}) <= 12000, 'complete private Git object snapshot domain differs')
    physical = sorted((SOURCE / '.git/objects').glob('[0-9a-f][0-9a-f]/*'))
    require({p.parent.name + p.name for p in physical} == {r['oid'] for r in rows}, 'complete private Git object domain changed')
    for row in rows:
        tick(); path = SOURCE / '.git/objects' / row['oid'][:2] / row['oid'][2:]
        compressed, stamp_now = read(path, row['storage'])
        require(list(stamp_now) == row['physical'] and stat.S_IMODE(stamp_now[2]) == 0o400, 'complete private object physical identity changed')
        packet = zlib.decompress(compressed); header, body = packet.split(b'\0', 1)
        require(header == row['kind'].encode() + b' ' + str(len(body)).encode() and pin(body) == row['body'] and
                sha1(packet).hexdigest() == row['oid'], 'complete private Git object content changed')

def capture_roots(data):
    rows = []
    for row in data['roots']:
        path = ROOTS / row['name']; raw, physical = read(path, {k: row[k] for k in ('bytes','sha256')})
        require(stat.S_IMODE(physical[2]) == 0o500 and object_id('blob', raw) == row['git_blob'], 'original root identity differs')
        rows.append({'name': row['name'], 'path': str(path), **pin(raw), 'physical': list(physical)})
    receipt, physical = read(ROOTS / 'original-roots.json')
    wanted = {'bootstrap': [{k: row[k] for k in ('name','path','bytes','sha256')} for row in rows]}
    require(json.loads(receipt) == wanted, 'new root receipt must only describe the seven actual inputs')
    return {'roots': rows, 'receipt': {'pin': pin(receipt), 'physical': list(physical)}}

BUDGET = 1200
OUT = Path(NEW_STEM + '-native-author')
PREPARATION_PIN = {'bytes': 20340, 'sha256': '867e65bb15a79cc50046148fb1164bd07ad7b79b148090e8c95d0c86e2d9e647'}
PREPARATION_AUTHORITY_PIN = {'bytes': 734, 'sha256': 'fc0f3ebfa0641682efd7d249af642717db199bb1265b627cc2512787c4ce5582'}
HOST_PIN = {'bytes': 6989, 'sha256': 'ebb0eaa1726fe4397820d62f272d993e62132b0b0195b1af5c9c50b2acbf8f5e'}
HOST_AUTHORITY_PIN = {'bytes': 732, 'sha256': 'f33232e2745ed7ce4a9cfe475351d205ae805de0c14a1b84a270a961a2a3e04b'}
START = time.monotonic()
deadline = START + BUDGET

def verify_preseed(data):
    root = OUT / 'preseed'
    raw, _ = read(root / 'report.json')
    record = json.loads(raw); expected = data['expectations']
    require(record['passed'] is True and record['current_source_pins_preserved'] is True and
            record['whole_cold_qualified'] is False and record['whole_native_delivery_qualified'] is False and
            record['target_or_successor_compiler_used'] is False and record['historical_qualification_reused'] is False and
            record['source'] == str(SOURCE), 'actual native preseed scope or completion differs')
    require(len(record['sources']) == 16 and sorted(record['sources']) == expected['preseed_source_paths'] and
            len(record['invocations']) == 61 and [r['label'] for r in record['invocations']] == expected['preseed_labels'],
            'complete original 61-call / 16-source selection differs')
    for name, source_pin in record['sources'].items():
        require(source_pin == {k: data['current'][name][k] for k in ('bytes','sha256')}, 'preseed source differs from complete current source')
        read(SOURCE / name, source_pin)
    streams = []
    for number, row in enumerate(record['invocations']):
        tick(); prefix = root / 'calls' / ('%03d-' % number + row['label'])
        require(row['returncode'] == 0 and row['stderr'] == pin(b'') and row['stdout']['bytes'] > 0,
                'original native preseed call did not produce complete clean output')
        read(Path(row['executable']), row['executable_pin'])
        item = {'number': number, 'label': row['label'], 'original_timeout_seconds': 30}
        for key, suffix in (('input','.stdin.bin'),('stdout','.stdout.bin'),('stderr','.stderr.bin')):
            path = prefix.with_suffix(suffix); body, _ = read(path, row[key])
            item[key] = {'path': str(path), **pin(body)}
        streams.append(item)
    reference = json.loads(data['payload']['references/S6-original-preseed-report.json'])
    require(set(record['products']) == set(reference['products']), 'complete preparation product role domain differs')
    for name, row in record['products'].items():
        path = Path(row['path']); require(path.parent == root / 'products' and path.name == name, 'current preparation product location differs')
        read(path, {k: row[k] for k in ('bytes','sha256')})
    require([r['name'] for r in record['historical_bootstrap_inputs']] == list(ROOT_NAMES) and
            [r['name'] for r in record['initial_roots']] == list(ROOT_NAMES), 'historical and current root roles differ')
    for row, original in zip(record['historical_bootstrap_inputs'], data['roots']):
        require({k: row[k] for k in ('bytes','sha256')} == {k: original[k] for k in ('bytes','sha256')}, 'original root pin changed')
        read(Path(row['path']), {k: row[k] for k in ('bytes','sha256')})
    for row in record['initial_roots']:
        read(Path(row['path']), {k: row[k] for k in ('bytes','sha256')})
    return record, {'report': {'path': str(root / 'report.json'), **pin(raw)}, 'invocations': streams,
                    'complete_61_raw_three_streams_read': True, 'qualification_transferred': False}

def strict_inner_call(row, label, data):
    root = OUT / 'preparation'; cap = 30 if label == 'native-contract-producer' else 120
    owned = row['process_ownership']; clean = owned['cleanup']
    require(owned.get('preparation_completed') is True and owned.get('status') == 'OWNED_PROCESS_COMPLETED' and
            owned.get('supervisor_returncode') == 0 and owned.get('returncode') == 0 and
            owned.get('qualification_seconds') == cap and owned.get('cleanup_seconds') == 3 and
            owned.get('subreaper_enabled') is True and owned.get('exit_observed_before_deadline') is True and
            owned.get('timed_out') is False and owned.get('event_overflow') is False and
            not owned.get('interrupted_signals') and owned.get('terminated_descendants') == 0 and
            not [x for x in owned.get('events', []) if x.get('kind') == 'owned_child_sigkill'] and
            clean.get('complete') is True and clean.get('observed_echild') is True and clean.get('leader_reaped') is True and
            clean.get('deadline_exceeded') is False and not clean.get('errors') and not clean.get('remaining_direct_children'),
            'strict original inner owner failed: ' + label)
    request_path = root / (label + '.owner.json.request.json')
    receipt_path = root / (label + '.owner.json')
    request_raw, _ = read(request_path); receipt_raw, _ = read(receipt_path)
    request = json.loads(request_raw); receipt = json.loads(receipt_raw)
    require(sha256(request_raw).hexdigest() == owned['request_sha256'] == receipt['request_sha256'] and
            sha256(receipt_raw).hexdigest() == owned['receipt_sha256'] and
            all(owned.get(k) == v for k, v in receipt.items()), 'complete original request/receipt binding differs: ' + label)
    implementation = data['current']['tools/hia_selfhost_process_owner.py']['sha256']
    require(request['implementation_sha256'] == receipt['implementation_sha256'] == owned['implementation_sha256'] == implementation and
            request['qualification_seconds'] == cap and request['cleanup_seconds'] == 3 and request['cwd'] == str(SOURCE) and
            request['deadline_ns'] - request['started_ns'] == cap * 1000000000,
            'original owner implementation or absolute cap differs: ' + label)
    streams = {'request': {'path': str(request_path), **pin(request_raw)}, 'receipt': {'path': str(receipt_path), **pin(receipt_raw)}}
    for key, path in (('stdout',root / (label + '.stdout')), ('stderr',root / (label + '.stderr')),
                      ('owner_stdout',root / (label + '.owner.json.stdout.log')),
                      ('owner_stderr',root / (label + '.owner.json.stderr.log'))):
        body, _ = read(path)
        if key in ('stdout','stderr'):
            require(pin(body) == row[key] and request[key + '_path'] == str(path), 'full inner call stream differs: ' + label)
        streams[key] = {'path': str(path), **pin(body)}
    if label == 'native-contract-producer':
        body, _ = read(root / (label + '.input'), row['input'])
        require(body == read(root / 'contract-producer-input.hiascg')[0], 'same native contract input transport differs')
        streams['input'] = {'path': str(root / (label + '.input')), **pin(body)}
    return {'label': label, 'cap_seconds': cap, 'cleanup_seconds': 3, 'complete': True, 'files': streams}

def verify_author(data, preseed):
    root = OUT / 'preparation'; raw, _ = read(root / 'report.json'); report = json.loads(raw)
    labels = data['expectations']['author_labels']
    require(report['passed'] is True and report['source'] == str(SOURCE) and report['base_commit'] == F6_API and
            report['whole_cold_qualified'] is False and report['whole_native_delivery_qualified'] is False and
            report['target_or_successor_compiler_used'] is False and report['development_authoring'] is True and
            report['source_count'] == 1926 and report['frontend_vm_profile'] == 'inline-read-guarded-word-c2-coordinator-v1' and
            report['source_authority'] == CURRENT_AUTHORITY and report['phase_count'] == 60 and report['qualification_nodes'] == 479890 and
            report['plan_regeneration_twice_exact'] is True and
            len(report['calls']) == 14 and [r['label'] for r in report['calls']] == labels,
            'actual complete 14-author current-source report differs')
    inner = []
    for row, label in zip(report['calls'], labels):
        require(row['returncode'] == 0, 'original complete inner command failed: ' + label)
        inner.append(strict_inner_call(row, label, data))
    require(report['native_producer'] == preseed['products']['hia-source-contract'], 'native source contract producer is not from this same preseed')
    contract_name = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
    contract_raw, _ = read(SOURCE / contract_name, report['native_contract'])
    require(contract_raw == read(root / 'native-contract-producer.stdout')[0], 'current contract differs from actual native stdout')
    metadata, _ = read(SOURCE / 'docs/HIA_NATIVE_SELFHOST_METADATA.json', report['metadata'])
    support = json.loads(contract_raw); contract_metadata = json.loads(contract_raw)
    contract_metadata['source_identity']['files'] = {}
    require(contract_metadata == json.loads(metadata), 'complete native contract metadata differs')
    authority_raw, _ = read(SOURCE / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json', CURRENT_AUTHORITY)
    paths = json.loads(authority_raw)['paths']
    require(paths == sorted(set(paths)) and len(paths) == 1926 and contract_name in paths, 'complete current native source domain differs')
    files = {}; byte_counts = {}
    for name in paths:
        body, _ = read(SOURCE / name); files[name] = sha256(body).hexdigest(); byte_counts[name] = len(body)
    require(support['source_identity']['files'] == {n: files[n] for n in paths if n != contract_name},
            'native Support complete 1925 plus self relation differs')
    manifest = b'HIASXM01' + struct.pack('<3Q', len(files), 1, 0) + b''.join(
        struct.pack('<2Q', len(name.encode('ascii')), byte_counts[name]) + bytes.fromhex(files[name]) + name.encode('ascii') for name in paths)
    require(read(root / 'source-manifest.hiasxm', report['source_manifest'])[0] == manifest and
            json.loads(read(root / 'source-manifest.json')[0]) == files, 'entire native source manifest differs')
    require(read(SOURCE / 'examples/hia_bootstrap/cold_report_admit.hepta')[0] ==
            read(SOURCE / 'examples/hia_bootstrap/source_release_cold_admit.hepta')[0], 'original gate alias complete bytes differ')
    stderr = read(root / 'source-builder-binding-controls.stderr')[0].decode('utf-8')
    methods = re.findall(r'(?m)^(test_\S+) \(([^\n)]+)\) \.\.\. ok$', stderr)
    require(len(methods) == len(set(methods)) == 54 and re.search(r'(?m)^Ran 54 tests in [0-9.]+s\s*\n\s*OK\s*$', stderr) and
            'skipped' not in stderr, 'all original 54 controls including the old 21-method compatibility suite must finish')
    review = {'report': {'path': str(root / 'report.json'), **pin(raw)}, 'inner_calls': inner,
              'method_ids': [list(x) for x in methods], 'native_contract_actual_stdout': pin(contract_raw),
              'source_paths': len(files), 'support_inputs': len(support['source_identity']['files']),
              'whole_cold_qualified': False, 'worker_qualified': False}
    return report, review, paths

def capacity_observations(changed, data):
    authority = json.loads(read(SOURCE / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json', CURRENT_AUTHORITY)[0])['paths']
    fixed = {'examples/hia_bootstrap/' + stem + '.hepta' for stem in (
        'source_worker_manifest_compat_v1', 'source_worker_manifest_current', 'source_worker_manifest_default',
        'agent_schema', 'agent_payload_schema', 'agent_plan_schema', 'agent_response_schema', 'agent_verify_response_schema',
        'release_owner', 'release_dag', 'native_wheel_owner', 'native_wheel_dag')}
    fixed.update('examples/hia_bootstrap/' + stem + '_' + kind + '.hepta'
                 for stem in ('worker_install', 'worker_install_v1', 'worker_install_v2')
                 for kind in ('owner', 'dag', 'owner_packer', 'entry', 'entry_packer', 'entry_bind'))
    fixed.update(('examples/hia_bootstrap/source_worker_install_bind.hepta',
                  'examples/hia_bootstrap/source_worker_install_bind_v1.hepta',
                  'examples/hia_bootstrap/source_worker_install_identity.hepta'))
    require(fixed <= set(authority), 'all three explicit Worker protocol capacities must remain in the current authority')
    fixed.update(n for n in authority if any('/' + stem in n for stem in (
        'core_typed_workspace', 'core_chain_workspace', 'typed_native_coordinator_manifest', 'typed_native_coordinator_packer')))
    selected = sorted(set(changed) | fixed)
    result = []
    for name in selected:
        body, _ = read(SOURCE / name)
        if name.endswith('.hepta') and body.startswith(b'hia-asm.v1 hepta.hia.program.v8 '):
            lines = body.decode().splitlines()
            functions = sum(x.startswith('fn ') for x in lines); blocks = sum(x.startswith('block ') for x in lines)
            instructions = sum(x.startswith('  ') and ' = ' in x for x in lines)
            terminators = sum(x.startswith('  ') and ' = ' not in x for x in lines)
            require(terminators == blocks, 'canonical one-terminator-per-block extent differs: ' + name)
            result.append({'path': name, **pin(body), 'functions': functions, 'blocks': blocks,
                           'assignment_instructions': instructions, 'terminators': terminators,
                           'limits': {'functions': 128, 'blocks': 1536, 'assignment_instructions': 8192},
                           'within_original_limits': functions <= 128 and blocks <= 1536 and instructions <= 8192,
                           'compiled': False, 'semantic_admission_verified': False})
        elif name.endswith('.hiastd') and body.startswith(b'HIASTD01'):
            require(len(body) >= 24, 'native recipe header differs: ' + name)
            count, published = struct.unpack_from('<2Q', body, 8); offset = 24; largest = publications = 0
            for _ in range(count):
                require(offset + 32 <= len(body), 'native recipe node header truncated')
                operation, _, argc, size = struct.unpack_from('<4Q', body, offset)
                publications += int(operation == 7)
                largest = max(largest, argc); offset += 32 + argc * 8 + size
                require(offset <= len(body), 'native recipe node extent differs')
            require(offset == len(body) and publications == published, 'native recipe terminal extent or publish count differs')
            result.append({'path': name, **pin(body), 'nodes': count, 'published': published, 'maximum_args': largest,
                           'limits': {'bytes': 1048576, 'nodes': 8192, 'args': 512},
                           'within_original_limits': len(body) <= 1048576 and count <= 8192 and largest <= 512,
                           'compiled': False, 'semantic_admission_verified': False})
        else:
            result.append({'path': name, **pin(body), 'magic_prefix_hex': body[:8].hex(),
                           'capacity_not_applicable': True, 'compiled': False, 'semantic_admission_verified': False,
                           'scope': 'Complete data output; not a canonical assembly or HIASTD01 recipe.'})
    return result

def main():
    require(all(p['bytes'] > 0 for p in (PREPARATION_PIN, PREPARATION_AUTHORITY_PIN, HOST_PIN, HOST_AUTHORITY_PIN)),
            'native author template is not launchable')
    require(len(sys.argv) == 2 and re.fullmatch('[0-9a-f]{64}', sys.argv[1]), 'fixed self pin required')
    own_raw, _ = read(Path(__file__)); require(sha256(own_raw).hexdigest() == sys.argv[1], 'observer self bytes')
    held(Path(__file__), pin(own_raw)); os.umask(0o077)
    OUT.mkdir(mode=0o700, exist_ok=False); tmp = OUT / 'tmp'; tmp.mkdir(mode=0o700)
    env = preparation_environment(tmp); owner = WorkflowProcessOwner()
    result = {'schema': 'hepta.audit.coordinator-complete-native-source-author.v1', 'passed': False,
              'budget_seconds': BUDGET, 'source': str(SOURCE), 'commands': [], 'errors': [],
              'development_parent': F6_API, 'source_is_explicit_development_overlay': True,
              'preseed_expected_invocations': 61, 'native_author_expected_calls': 14,
              'whole_cold_qualified': False, 'whole_native_delivery_qualified': False, 'worker_qualified': False,
              'environment': env}
    data = preparation = None; before_physical = None; git_before = roots_before = None
    try:
        data = load_current_inputs(); preparation = checked_preparation(PREPARATION_PIN, PREPARATION_AUTHORITY_PIN)
        host = json.loads(held(Path(NEW_STEM + '-host-controls/RESULT.json'), HOST_PIN))
        authority = json.loads(held(Path(NEW_STEM + '.HOST.AUTHORITY.raw.json'), HOST_AUTHORITY_PIN))
        require(host['passed'] is True and host['source_unchanged'] and host['git_and_roots_unchanged'] and host['inputs_unchanged'] and
                len(host['method_ids']) == 11 and owner_ok(host['owner_after_body']) and owner_ok(host['owner_terminal']) and
                all(r['exit_code'] == 0 and owner_ok(r['process_ownership']) for r in host['commands']), 'actual current host controls incomplete')
        require(authority['state'] == 'succeeded' and authority['exit_code'] == 0 and authority['output_complete'] and
                authority['output_durable'] and authority['terminal_publication_confirmed'] and not authority['timed_out'], 'host terminal incomplete')
        before, before_physical = capture(SOURCE, data['current'])
        require({n: list(s) for n, s in before_physical.items()} == preparation['_source_physical'], 'native author source differs from actual preparation physical identity')
        result['source_before'] = output_json('SOURCE-before.json', {'files': before, 'physical': before_physical, 'tree': tree(data['current'])})
        git_before = git_small_seal(SOURCE); roots_before = capture_roots(data)
        command(owner, result, '00-original-native-preseed', ['/usr/bin/python3', '-I', '-B',
                str(SOURCE / 'tools/hia_native_cold_preseed.py'), '--source', str(SOURCE), '--output', str(OUT / 'preseed'),
                '--root-receipt', str(ROOTS / 'original-roots.json')], BUDGET, env)
        preseed, preseed_review = verify_preseed(data)
        result['preseed_review'] = output_json('PRESEED-COMPLETE-REVIEW.json', preseed_review)
        command(owner, result, '01-original-complete-native-author', ['/usr/bin/python3', '-I', '-B',
                str(SOURCE / 'tools/hia_native_front_word_c2_coordinator_prepare.py'),
                '--frontend-vm-profile', 'inline-read-guarded-word-c2-coordinator-v1', '--source', str(SOURCE),
                '--base', F6_API, '--preseed', str(OUT / 'preseed'), '--output', str(OUT / 'preparation')], BUDGET, env)
        inner, review, native_paths = verify_author(data, preseed)
        result['inner_review'] = output_json('AUTHOR-COMPLETE-REVIEW.json', review)
        result['native_contract'] = inner['native_contract']; result['actual_native_source_count'] = 1926
        result['body_completed'] = True
    except BaseException as error:
        result['errors'].append({'error': type(error).__name__ + ': ' + str(error), 'traceback': traceback.format_exc()})
    finally:
        result['owner_after_body'] = owner.finish()
        if data is not None and before_physical is not None:
            try:
                after, after_physical = observe_tree(SOURCE); current = {r['path']: r for r in after}
                require(set(current) == set(data['current']), 'native author changed the complete source path domain')
                authority_raw, _ = read(SOURCE / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json', CURRENT_AUTHORITY)
                allowed = set(json.loads(authority_raw)['paths']) | {'examples/hia_bootstrap/cold_build_plans/build-plan.json',
                    'examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json',
                    'docs/HIA_WORKER_MANIFEST_CURRENT_RECORDS.json',
                    'examples/hia_bootstrap/cold_report_admit.hepta'}
                physical_rewrite_only = {
                    'docs/HIA_ARTIFACT_PAGE_MANIFEST_RECORDS.json',
                    'docs/HIA_CORE_COMPANION_WORKER_MANIFEST_RECORDS.json',
                    'examples/hia_bootstrap/cold_plans/base.json',
                    'examples/hia_bootstrap/cold_plans/reference-core.json',
                    'examples/hia_bootstrap/cold_plans/reference-names.json'}
                require(not allowed.intersection(physical_rewrite_only) and
                        physical_rewrite_only <= set(current), 'fixed authoring write domains overlap or differ')
                changed = [n for n in sorted(current) if current[n] != data['current'][n]]
                require(set(changed) <= allowed, 'native author changed an undeclared authoring source domain')
                require(all(current[n] == data['current'][n] for n in physical_rewrite_only),
                        'byte-identical development authoring output changed content or mode')
                require(all(after_physical[n] == before_physical[n]
                            for n in current if n not in allowed | physical_rewrite_only),
                        'non-generated source physical identity changed')
                result['declared_content_output_additions'] = [
                    'docs/HIA_WORKER_MANIFEST_CURRENT_RECORDS.json',
                    'examples/hia_bootstrap/cold_report_admit.hepta']
                result['declared_byte_identical_physical_rewrites'] = sorted(physical_rewrite_only)
                result['actual_physical_rewrites'] = [n for n in sorted(current)
                    if after_physical[n] != before_physical[n]]
                result['source_after'] = output_json('SOURCE-after.json', {'files': after, 'physical': after_physical, 'tree': tree(current)})
                result['changed_paths'] = changed; result['source_after_tree'] = tree(current)
                for name in changed: write(OUT / 'generated-source' / name, read(SOURCE / name)[0])
                capacities = capacity_observations(changed, data)
                result['capacity_observations'] = output_json('CAPACITY-OBSERVATIONS.json', {'files': capacities,
                    'scope': 'Canonical counts and complete framing only; no semantic or native compilation acceptance.'})
                bounded = [r for r in capacities if 'within_original_limits' in r]
                require(bounded and all(r['within_original_limits'] for r in bounded), 'original scalar or recipe capacity exceeded')
                require(git_small_seal(SOURCE) == git_before and capture_roots(data) == roots_before, 'private original Git metadata or bootstrap roots changed')
                verify_git_snapshot(preparation['_objects'])
                result['complete_terminal_source_seal'] = True; result['git_and_roots_unchanged'] = True
            except BaseException as error:
                result['errors'].append({'source_terminal_error': type(error).__name__ + ': ' + str(error)})
        try:
            seal_inputs(); result['inputs_unchanged'] = True
        except BaseException as error:
            result['errors'].append({'input_terminal_error': type(error).__name__ + ': ' + str(error)})
        result['owner_terminal'] = owner.finish(); result['elapsed_seconds'] = time.monotonic() - START
        result['passed'] = bool(result.get('body_completed') and result.get('complete_terminal_source_seal') and
            result.get('git_and_roots_unchanged') and result.get('inputs_unchanged') and not result['errors'] and result['elapsed_seconds'] <= BUDGET and
            owner_ok(result['owner_after_body']) and owner_ok(result['owner_terminal']) and
            all(row.get('exit_code') == 0 and owner_ok(row['process_ownership']) for row in result['commands']))
        output_json('RESULT.json', result); print(json.dumps(result, sort_keys=True), flush=True)
    return 0 if result['passed'] else 1

if __name__ == '__main__':
    raise SystemExit(main())
