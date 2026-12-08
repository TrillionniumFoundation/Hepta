from pathlib import Path
from hashlib import sha1, sha256
import json, os, stat, subprocess, time, traceback
os.umask(0o022)

base = Path('/home/qq/hia-audit-96e358051fdd-backend-source-S4-native-v2/source')
cache = Path('/home/qq/hia-audit-96e358051fdd-backend-source-S3-native-v5/source')
root = Path('/home/qq/hia-audit-96e358051fdd-backend-final-F4-v1')
root.mkdir(mode=0o700); target = root / 'source'; target.mkdir(mode=0o700)
pack_path = Path('/home/qq/hia-audit-96e358051fdd-backend-F4-publication-v1/candidate-from-S4.thin.pack')
old = '17cd3de53a8da933cbe3425a3e5e11c2469c747e'
old_tree = 'af2d4aac2771c2867d3b4ab1657e191ef795f538'
head = '017242f1b0464149237165772a1d83fb01fbe3ca'
tree = 'd363c81b38d4b4ad4eb09f8cc648956382b67df1'
started = time.monotonic(); deadline = started + 240
env = dict(os.environ, GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0')
for key in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_ALTERNATE_OBJECT_DIRECTORIES', 'PYTHONPATH', 'PYTHONHOME', 'PYTHONOPTIMIZE'):
    env.pop(key, None)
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
def metadata(source):
    value = {}
    for key in ('extensions.partialclone', 'remote.origin.promisor', 'remote.origin.partialclonefilter'):
        result = run(source, ['config', '--get', key]); assert result.returncode in (0, 1)
        value[key] = result.stdout.decode().strip() if result.returncode == 0 else None
    return value

warnings = []
report = {'schema': 'hepta.audit.exact-F4-source-materialization.v1', 'source': str(base), 'target': str(target), 'head': head, 'tree': tree, 'parents': [old], 'source_files': 9324, 'source_bytes': 600290683, 'all_history_available': False, 'product_protocols_executed': False, 'errors': []}
try:
    base_raw = g(base, 'cat-file', 'commit', old, allow_stderr=True)
    assert pin(base_raw) == {'bytes':725,'sha256':'59aca02d3def4517960b0c270b1a9d54a4d01423d9293122d235b3fe34100acf'}
    before = capture(base, old, old_tree, 600290683, copy=target)
    (root / 'BASE-INPUTS-before.json').write_text(json.dumps(before, sort_keys=True, indent=2) + '\n')
    required_config = {'remote.origin.promisor': 'true', 'remote.origin.partialclonefilter': 'blob:none'}
    base_config = metadata(base)
    authority = base
    if any(base_config[key] != value for key, value in required_config.items()):
        cache_raw = g(cache, 'cat-file', 'commit', 'e8be82adc12824b0193fb544a5d74f2df086263f', allow_stderr=True)
        assert pin(cache_raw) == {'bytes': 889, 'sha256': 'c5bb89da42147094e7ddb4b662c275bc1143734ba18a7fc4d1789dab10cdcf6d'}
        assert g(cache, 'rev-parse', 'HEAD', allow_stderr=True).decode().strip() == 'e8be82adc12824b0193fb544a5d74f2df086263f'
        assert all(metadata(cache)[key] == value for key, value in required_config.items())
        authority = cache
    expected_config = metadata(authority)
    report['required_config_from_prior_successful_cache_repair'] = required_config
    report['base_git_metadata'] = base_config
    report['promisor_metadata_authority'] = str(authority)
    report['actual_inherited_promisor_metadata'] = metadata(authority)
    ordered, visiting = [], set()
    def visit(directory):
        directory = directory.resolve(strict=True)
        if directory in ordered: return
        assert directory not in visiting and directory.is_dir()
        visiting.add(directory)
        alternate = directory / 'info/alternates'
        if alternate.exists():
            for line in alternate.read_text().splitlines():
                if line:
                    child = Path(line); visit(child if child.is_absolute() else directory / child)
        visiting.remove(directory); ordered.append(directory)
    base_git = Path(g(base, 'rev-parse', '--absolute-git-dir', allow_stderr=True).decode().strip())
    authority_git = Path(g(authority, 'rev-parse', '--absolute-git-dir', allow_stderr=True).decode().strip())
    visit(base_git / 'objects'); visit(authority_git / 'objects')
    g(target, 'init', '-q')
    (target / '.git/objects/info/alternates').write_text(''.join(str(path) + '\n' for path in ordered))
    for key, value in expected_config.items():
        if value is not None: g(target, 'config', key, value)
    g(target, 'config', 'remote.origin.url', 'https://github.com/TrillionniumFoundation/Hepta.git')
    shallow = base_git / 'shallow'
    if shallow.exists():
        actual = shallow.read_bytes(); (target / '.git/shallow').write_bytes(actual)
        report['actual_base_shallow_copied'] = pin(actual)
    g(target, 'read-tree', old); g(target, 'update-ref', 'HEAD', old)
    pack, _ = regular(pack_path)
    assert pin(pack) == {'bytes':3698,'sha256':'b81b4ed645ea758c6788dc499df1d57a30d8a5e6ef79e9d0068c3fa0bade8e58'}
    report['index_pack_stdout'] = g(target, 'index-pack', '--stdin', '--fix-thin', data=pack).decode()
    raw = g(target, 'cat-file', 'commit', head)
    assert pin(raw) == {'bytes':881,'sha256':'29232598c318ad98f93c4f93f5ca1c5655bcc36877a185b5ca03c43a211d8c8a'}
    assert sha1(b'commit ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == head
    assert raw.splitlines()[0] == ('tree ' + tree).encode()
    assert [line for line in raw.split(b'\n\n', 1)[0].splitlines() if line.startswith(b'parent ')] == [('parent ' + old).encode()]
    (root / 'COMMIT.raw').write_bytes(raw)
    g(target, 'read-tree', '--reset', '-u', head); g(target, 'update-ref', 'HEAD', head)
    final = capture(target, head, tree, 600290683)
    encoded = (json.dumps(final, sort_keys=True, indent=2) + '\n').encode()
    assert pin(encoded) == {'bytes': 2755863, 'sha256': '12c930a6aa6b6b246d0db49e246b5c68491218a5565352bcb88af7b57e45ab5d'}
    (root / 'INPUTS.json').write_bytes(encoded)
    after = capture(base, old, old_tree, 600290683); assert before == after
    (root / 'BASE-INPUTS-after.json').write_text(json.dumps(after, sort_keys=True, indent=2) + '\n')
    assert g(base, 'cat-file', 'commit', old, allow_stderr=True) == base_raw
    assert metadata(base) == base_config and metadata(authority) == expected_config
    assert metadata(target) == expected_config
    remaining()
    report.update(passed=True, base_source_full_bytes_modes_head_index_tree_unchanged=True, actual_target_manifest=pin(encoded), raw_commit=pin(raw), source_git_metadata_ready=True, dependency_first_object_directories=[str(path) for path in ordered])
except BaseException:
    report['passed'] = False; report['errors'].append(traceback.format_exc())
finally:
    report['git_stderr_observations'] = warnings
    report['elapsed_seconds'] = time.monotonic() - started
    (root / 'RESULT.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
print(json.dumps({'passed': report['passed'], 'output': str(root), 'result': pin((root / 'RESULT.json').read_bytes())}, sort_keys=True))
raise SystemExit(0 if report['passed'] else 1)
