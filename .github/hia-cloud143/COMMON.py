from pathlib import Path
import hashlib, json, os, stat
from collections import deque
from concurrent.futures import ThreadPoolExecutor

FIELDS = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
CONFIG_PATH = Path(os.environ['HIA_CLOUD143_CONFIG'])
CONFIG = json.loads(CONFIG_PATH.read_bytes())
ROOT = Path(CONFIG['evidence_root'])
SOURCE = Path(CONFIG['source'])
VENV = Path(CONFIG['python_prefix'])
BASE = Path(CONFIG['python_base'])
PYTHON = Path(CONFIG['python'])
GIT = Path(CONFIG['git'])
AUTOMATION = SOURCE / '.github/hia-cloud143'
INPUT = json.loads((AUTOMATION / 'INPUT.json').read_bytes())

def native(st):
    return {key: getattr(st, key) for key in FIELDS}

# Each file is freshly read in full on every call. No byte/hash cache is used.
PIN_CHUNK_BYTES = 1024 * 1024
CAPTURE_WORKERS = 4
CAPTURE_PENDING = 8

def pin(path):
    path = Path(path)
    before = path.stat()
    if not stat.S_ISREG(before.st_mode):
        raise ValueError('unstable regular input: ' + str(path))
    expected = native(before)
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NONBLOCK)
    try:
        opened = os.fstat(fd)
        if native(opened) != expected or not stat.S_ISREG(opened.st_mode):
            raise ValueError('unstable regular input: ' + str(path))
        sha256 = hashlib.sha256()
        git_blob = hashlib.sha1(b'blob ' + str(before.st_size).encode() + b'\0')
        size = 0
        while True:
            chunk = os.read(fd, min(PIN_CHUNK_BYTES, before.st_size - size + 1))
            if not chunk:
                break
            size += len(chunk)
            if size > before.st_size:
                raise ValueError('unstable regular input: ' + str(path))
            sha256.update(chunk)
            git_blob.update(chunk)
        closed = os.fstat(fd)
        after = path.stat()
        if native(closed) != expected or native(after) != expected or size != before.st_size:
            raise ValueError('unstable regular input: ' + str(path))
        return {'bytes': size, 'sha256': sha256.hexdigest(),
                'git_blob': git_blob.hexdigest(), 'native9': native(after)}
    finally:
        os.close(fd)

def _capture_row(root, path):
    st = path.lstat()
    row = {'path': path.relative_to(root).as_posix(), 'native9': native(st)}
    if stat.S_ISREG(st.st_mode):
        item = pin(path)
        if item['native9'] != native(st):
            raise ValueError('unstable regular input: ' + str(path))
        row.update(kind='file', **item)
    elif stat.S_ISLNK(st.st_mode):
        row.update(kind='symlink', target=os.readlink(path))
        path.resolve(strict=True)
    elif stat.S_ISDIR(st.st_mode):
        row['kind'] = 'directory'
    else:
        raise ValueError('special input: ' + str(path))
    return row

def capture(root):
    root = Path(root)
    rows = [{'path': '.', 'kind': 'directory', 'native9': native(root.lstat())}]
    paths = iter(sorted(root.rglob('*')))
    with ThreadPoolExecutor(max_workers=CAPTURE_WORKERS, thread_name_prefix='metadata-read') as pool:
        pending = deque()
        for _ in range(CAPTURE_PENDING):
            path = next(paths, None)
            if path is None:
                break
            pending.append(pool.submit(_capture_row, root, path))
        while pending:
            # Results remain in the original lexical order. The context joins
            # all started readers even when one result raises.
            rows.append(pending.popleft().result())
            path = next(paths, None)
            if path is not None:
                pending.append(pool.submit(_capture_row, root, path))
    return rows


def write(path, value):
    Path(path).write_bytes((json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2) + '\n').encode())

def environment(output):
    return {'PATH': str(VENV / 'bin') + ':/usr/local/bin:/usr/bin:/bin',
            'LANG': 'C.UTF-8', 'LC_ALL': 'C.UTF-8', 'TZ': 'UTC',
            'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONNOUSERSITE': '1', 'PYTHONHASHSEED': '0',
            'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null',
            'GIT_NO_LAZY_FETCH': '1', 'GIT_OPTIONAL_LOCKS': '0',
            'TMPDIR': str(Path(output) / 'tmp')}


def tree_for(rows):
 by={};trees={}
 for row in rows:
  p=Path(row['path']);d=p.parent.as_posix();by.setdefault(d,[]).append((p.name,row['mode'],row['git_blob'],False))
  for parent in p.parents:by.setdefault(parent.as_posix(),[])
 for directory in sorted(by,key=lambda p:(len(Path(p).parts),p),reverse=True):
  entries=by[directory];entries.sort(key=lambda v:(v[0]+('/' if v[3] else '')).encode())
  raw=b''.join((('40000' if isdir else mode)+' '+name).encode()+b'\0'+bytes.fromhex(sha) for name,mode,sha,isdir in entries)
  oid=hashlib.sha1(b'tree '+str(len(raw)).encode()+b'\0'+raw).hexdigest();trees[directory]={'git_tree':oid,'entries':len(entries),'bytes':len(raw)}
  if directory!='.':p=Path(directory);by[p.parent.as_posix()].append((p.name,'040000',oid,True))
 return trees['.']['git_tree'],trees


def require(value, message):
    if not value:
        raise ValueError(message)


def save(path, value):
    """Persist and read back the complete original JSON before it is accepted."""
    raw = (json.dumps(value, ensure_ascii=False, allow_nan=False,
                      sort_keys=True, indent=2) + '\n').encode()
    with Path(path).open('wb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    require(Path(path).read_bytes() == raw, 'persisted JSON differs: ' + str(path))
    return pin(path)


def preload_tool_modules():
    # The phase deadline has started before this complete import set.
    import bz2, ctypes, importlib.metadata, lzma, platform, ssl, subprocess, sys, sysconfig
    import xml.etree.ElementTree
    import jsonschema, yaml, z3, setuptools, wheel
    require(sys.version_info[:3] == (3, 14, 10), 'Python must be exactly 3.14.10')
    require(sys.platform == 'linux' and platform.machine() == 'x86_64',
            'new cloud profile requires Linux x86_64')
    require(Path(sys.prefix).resolve() == VENV.resolve()
            and Path(sys.base_prefix).resolve() == BASE.resolve()
            and VENV.resolve() != BASE.resolve(), 'new venv/base domains differ')
    require(Path(sys.executable).absolute() == PYTHON.absolute(),
            'the actual private interpreter entry differs')
    versions = {name: importlib.metadata.version(name)
                for name in INPUT['fixed_distributions']}
    require(versions == INPUT['fixed_distributions'], 'five fixed distributions differ')
    return {'version': sys.version, 'executable': str(PYTHON),
            'prefix': str(VENV), 'base_prefix': str(BASE),
            'platform': sys.platform, 'machine': platform.machine(),
            'fixed_distributions': versions,
            'all_distributions': sorted(
                (d.metadata.get('Name', ''), d.version)
                for d in importlib.metadata.distributions())}


def capture_domains():
    return {name: capture(path) for name, path in (
        ('source', SOURCE), ('python_prefix', VENV), ('python_base', BASE))}


def save_domains(output, suffix, domains):
    return {name: save(Path(output) / (name + '_' + suffix + '.json'), value)
            for name, value in domains.items()}


def mapping_snapshot(output, suffix):
    """New cloud file-mapping profile with complete fresh bytes.

    Raw anonymous VMAs are retained, without native image qualification.
    Every deleted named mapping is refused.
    """
    import re
    raw = Path('/proc/self/maps').read_bytes()
    target = Path(output) / ('MAPPINGS_' + suffix + '.txt')
    with target.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    allowed = [VENV.resolve(), BASE.resolve()]
    allowed += [Path(p).resolve() for p in ('/usr/lib', '/usr/lib64', '/lib', '/lib64')
                if Path(p).exists()]
    paths = set()
    for line in raw.decode('utf-8').splitlines():
        fields = line.split(None, 5)
        if len(fields) != 6 or not fields[5].startswith('/'):
            continue
        name = re.sub(r'\\([0-7]{3})', lambda m: chr(int(m[1], 8)), fields[5])
        require(not name.endswith(' (deleted)'), 'deleted mapped file: ' + name)
        path = Path(name).resolve(strict=True)
        require(any(path == root or path.is_relative_to(root) for root in allowed),
                'mapped file outside explicit cloud domains: ' + str(path))
        paths.add(path)
    result = {str(path): pin(path) for path in sorted(paths)}
    save(Path(output) / ('MAPPINGS_' + suffix + '.json'), result)
    return result


def source_rows(physical):
    rows = []
    for row in physical:
        name = row['path']
        if name == '.git' or name.startswith('.git/'):
            continue
        require(row['kind'] in ('file', 'directory'),
                'ordinary source contains a non-regular leaf: ' + name)
        if row['kind'] == 'file':
            require(row['native9']['st_nlink'] == 1,
                    'ordinary source leaf is not independently linked: ' + name)
            rows.append({k: row[k] for k in ('path', 'bytes', 'sha256', 'git_blob')} | {
                'mode': '100755' if row['native9']['st_mode'] & 0o111 else '100644'})
    return sorted(rows, key=lambda r: r['path'])


def project_rows(rows):
    extras = set(INPUT['automation_paths'])
    require(extras <= {r['path'] for r in rows}, 'an automation input is missing')
    project = [r for r in rows if r['path'] not in extras]
    require(len(rows) == INPUT['expected_full_source_files'], 'full source count differs')
    require(len(project) == INPUT['project_source_files'], 'project source count differs')
    require(sum(r['bytes'] for r in project) == INPUT['project_source_bytes'],
            'project source byte count differs')
    require(tree_for(project)[0] == INPUT['project_pre_author_tree'],
            'complete reviewed pre-author project tree differs')
    by = {r['path']: r for r in project}
    for selected in INPUT['reviewed_source_pins']:
        require(by[selected['path']] == selected,
                'reviewed source input differs: ' + selected['path'])
    return project


def ensure_original_sequence(commands):
    require(len(commands) == INPUT['original_commands_expected'] == 143,
            'original 143 command count differs')
    require(json.loads(json.dumps(commands)) == INPUT['expected_commands'],
            'complete original command order or argv differs')


def read_generated_after(path, row):
    raw = Path(path).read_bytes()
    require(len(raw) == row['bytes'] and hashlib.sha256(raw).hexdigest() == row['sha256']
            and pin(path) == {k: row[k] for k in ('bytes', 'sha256', 'git_blob', 'native9')},
            'generated after bytes or complete physical identity changed: ' + str(path))
    return raw


def admit_directory_rewrites(first, last, changed_directories, rewritten):
    parents = {Path(name).parent.as_posix() for name in rewritten}
    identity = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink')
    for name in changed_directories:
        require(name != '.git' and not name.startswith('.git/') and name in parents,
                'directory changed outside an actually rewritten output parent: ' + name)
        require(first[name]['kind'] == last[name]['kind'] == 'directory'
                and {k: first[name]['native9'][k] for k in identity}
                == {k: last[name]['native9'][k] for k in identity},
                'rewritten-output parent directory identity changed: ' + name)


def run_recorded(args, *, output, label, remaining, records, maximum=None):
    import subprocess, time
    output = Path(output)
    budget = remaining() if maximum is None else min(maximum, remaining())
    record = {'label': label, 'argv': [str(a) for a in args], 'budget_seconds': budget}
    records.append(record)
    started = time.monotonic()
    with (output / (label + '.stdout')).open('xb') as stdout, \
            (output / (label + '.stderr')).open('xb') as stderr:
        try:
            child = subprocess.run(record['argv'], cwd=SOURCE, env=environment(output),
                                   stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                                   timeout=budget)
            record['returncode'] = child.returncode
        except BaseException as error:
            record['error'] = type(error).__name__ + ': ' + str(error)
            raise
        finally:
            stdout.flush(); stderr.flush()
            os.fsync(stdout.fileno()); os.fsync(stderr.fileno())
            record['elapsed_seconds'] = time.monotonic() - started
            record['stdout'] = pin(output / (label + '.stdout'))
            record['stderr'] = pin(output / (label + '.stderr'))
    raw = (output / (label + '.stdout')).read_bytes()
    require(len(raw) == record['stdout']['bytes']
            and hashlib.sha256(raw).hexdigest() == record['stdout']['sha256'],
            'recorded stdout changed before consumption: ' + label)
    remaining()
    require(time.monotonic() - started < budget, 'original command deadline after complete streams: ' + label)
    require(child.returncode == 0, 'original command failed: ' + label)
    return raw


def held_inputs():
    paths = [AUTOMATION / Path(name).name for name in INPUT['automation_paths']
             if name.startswith('.github/hia-cloud143/')]
    paths.extend([CONFIG_PATH, PYTHON.resolve(strict=True), GIT.resolve(strict=True),
                  SOURCE / INPUT['retirement_reference']['path']])
    return {str(path): pin(path) for path in paths}


def close_held(held, failures):
    for name, before in held.items():
        try:
            require(pin(name) == before, 'held input changed')
        except BaseException as error:
            failures.append('held: ' + name + ': ' + repr(error))


def finish_report(output, report, started, budget):
    import time
    report['elapsed_seconds'] = time.monotonic() - started
    if report['closure_failures'] or report['elapsed_seconds'] >= budget:
        report['status'] = 'FAIL'
    save(Path(output) / 'REPORT.json', report)
    print(json.dumps({k: report.get(k) for k in (
        'schema', 'status', 'completed_stages', 'source_files', 'candidate_tree',
        'related_natural_count', 'elapsed_seconds', 'error', 'closure_failures')},
        sort_keys=True), flush=True)
    if time.monotonic() - started >= budget:
        late = {'status': 'FAIL', 'error': 'original phase deadline after complete REPORT write',
                'elapsed_seconds': time.monotonic() - started, 'budget_seconds': budget}
        save(Path(output) / 'LATE_DELIVERY.json', late)
        return 1
    return 0 if report['status'] == 'PASS' else 1
