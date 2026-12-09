import hashlib, json, os, pathlib, stat, subprocess, sys, time, traceback

BASE = pathlib.Path('/home/qq/hia-audit-96e358051fdd-runtime-ai395-campaign-v1')
OLD = BASE / 'Runtime-successor-S4-F4-v1'
OLD_OUT = BASE / 'runtime-successor-S4-F4-source-v1'
OUT = BASE / 'runtime-after-clean73-source-v1'
REPO = OUT / 'source'
INPUT_DIR = BASE / 'runtime767-ai395-inputs-v1'
OWNER = BASE / 'runtime_workflow_owner_v2.py'
REFERENCE_COMMIT = '73d66a1dfc2d38d0a865e1f40544bdaa9ab9f5c1'
REFERENCE_TREE = '80735d70ccf6729b449a769de3fad19449752779'
REFERENCE_PARENTS = ['45b28f2bdd87757f03ad1c78db82964402064398']
COMMIT = '767f97a6d224611545b3e0f41c379ad326c5916a'
TREE = '4e4ba027318c86545daaaacf4bb9aad1c8da5b0c'
REFERENCE_RESULT_PIN = {'bytes': 17668, 'sha256': '0ef56e1c3a6917fc1c6e361b9479a029b0417dbe6c84ca1d85c827609906362e'}
REFERENCE_MAP_PIN = {'bytes': 12888598, 'sha256': '08b5e5b1cc81cb818f79259dfae197bc344f203b257b858e05919df3d0f71fcd'}
REFERENCE_RAW_PIN = {'bytes': 591, 'sha256': '76098c08f4f44bb1f915b0dd11c123c3df3d4b18fbdbc07bbe751d3c1c54b45e'}
SHALLOW_PIN = {'bytes': 82, 'sha256': 'b2c362640557b9d8ffab6ccb2bf8a4d320f6475502917a3567fb2d5b630f757c'}
SHALLOW_BOUNDARIES = ['512bf0a9fde9e97ba3b1c1f97e42f3481b6dbab8', '69b34953bc4fd3bedc2170374a993df08c2fad69']
OWNER_PIN = {'bytes': 7896, 'sha256': '62f703626faf526b1c8adf642b6706318343e0734f2d28b74659c21f582a3f3f'}
PACKET_PINS = {
    'DESKTOP-SOURCE-RESULT.json': {'bytes': 52389, 'sha256': '41d5a5f96adabcba7c0a39f5a0a950a76974be482a1847cfbb4932020397ee06'},
    'COMMIT.raw': {'bytes': 659, 'sha256': '104ca855951035031c1eb1034f35f061eb96f10ee87c388604a517aaf8bf65d7'},
    'hia-current-native-candidate.json': {'bytes': 375, 'sha256': '32c43547313320e723b690f04f88f85962f7079e4181842abdfc49ba1fc2f68c'},
    'hia-common-source-tuple.json': {'bytes': 764, 'sha256': '36c408539e5c9dd90662d100e22d7d8a978e962fc2fe767282cfdd4edc190926'},
}
TUPLE_PATHS = ('.github/hia-current-native-candidate.json', '.github/hia-common-source-tuple.json')
OLD_TUPLE_PINS = {
    '.github/hia-current-native-candidate.json': {'bytes': 375, 'sha256': 'ddb225aa5e63f2f4fd33f849669c1664003ba8373ecb9dbdb8fc8c2c17bc6aff'},
    '.github/hia-common-source-tuple.json': {'bytes': 764, 'sha256': '71936e94e76748d295aeff01570cd1d64fae9e26ed16e99430f6422e37991067'},
}
SOURCE_IDENTITY = {
    'commit': '2586e821a936bb980fb884f3b0cab641f037eb0c',
    'tree': '377a8eafa7b1f06af73fdeb8144cd9ce09b09179',
    'parents': ['017242f1b0464149237165772a1d83fb01fbe3ca'],
}
DISTRIBUTION_IDENTITY = {
    'commit': '18fe607db5f0c0b0b1ff950c7115e5d15e282095',
    'tree': 'd7a247203c0a9237d73e170483f6de5a1235ad39',
    'parents': ['2586e821a936bb980fb884f3b0cab641f037eb0c'],
}
COMMIT_DISTRIBUTION = DISTRIBUTION_IDENTITY['commit']
CATALOG_SHA256 = 'faa057a2318d88a0b4cd296f3eaf315c3a1dbbfd98909dc63c8bfa78a8398e74'
OBJECT_STORES = [
    (OLD / '.git/objects',
     (str(BASE / 'Runtime-final-C-v1/.git/objects') + '\n').encode(),
     {'bytes': 90, 'sha256': 'd0f2f5b06a9e71c056ddafb49181e988f119def9cfc0d20c752fb23cd11c386d'}),
    (BASE / 'Runtime-final-C-v1/.git/objects',
     (str(BASE / 'Runtime-C4/.git/objects') + '\n').encode(),
     {'bytes': 82, 'sha256': 'a13a69bd03cdba543ca3912649fe3330cbfcaca3b8c981ac124d9d8e8c52d73a'}),
    (BASE / 'Runtime-C4/.git/objects',
     b''.join((str(BASE / ('C4-full-source-v1/cache-%d.git/objects' % i)) + '\n').encode() for i in range(3)),
     {'bytes': 288, 'sha256': '10a5422ea6636081fdaea225b7361321998e308829731a94e074215439d64b61'}),
    *[(BASE / ('C4-full-source-v1/cache-%d.git/objects' % i), b'',
       {'bytes': 0, 'sha256': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'}) for i in range(3)],
]
os.umask(0o022)
ENV = {name: value for name, value in os.environ.items() if not name.startswith('GIT_')}
for name in ('PYTHONHOME', 'PYTHONPATH', 'LD_PRELOAD'):
    ENV.pop(name, None)
ENV.update(PYTHONDONTWRITEBYTECODE='1', GIT_OPTIONAL_LOCKS='0',
           GIT_TERMINAL_PROMPT='0', GIT_NO_LAZY_FETCH='1', LANG='C', LC_ALL='C')

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
def identity(info):
    return [info.st_dev, info.st_ino, info.st_size, info.st_mode, info.st_nlink, info.st_mtime_ns, info.st_ctime_ns]
def take(path):
    first = path.lstat()
    assert stat.S_ISREG(first.st_mode) and first.st_nlink == 1
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        before = os.fstat(stream.fileno())
        assert identity(before) == identity(first)
        raw = stream.read(before.st_size + 1)
        after = os.fstat(stream.fileno())
    assert identity(before) == identity(after) == identity(path.lstat()) and len(raw) == before.st_size
    return raw, identity(after)
def put(path, value):
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + '\n')
def capture(root, expected, *, existing_physical):
    actual_paths = set()
    directories = {}
    for directory, names, files in os.walk(root, followlinks=False):
        if pathlib.Path(directory) == root:
            names.remove('.git')
        for name in names:
            path = pathlib.Path(directory) / name
            value = path.lstat()
            assert stat.S_ISDIR(value.st_mode) and not path.is_symlink()
            directories[path.relative_to(root).as_posix()] = identity(value)
        actual_paths.update((pathlib.Path(directory) / name).relative_to(root).as_posix() for name in files)
    assert actual_paths == set(expected)
    output = {}
    for name, row in sorted(expected.items()):
        raw, observed = take(root / name)
        assert pin(raw) == {key: row[key] for key in ('bytes', 'sha256')}, name
        assert stat.S_IMODE(observed[3]) == int(row['mode'][-3:], 8), name
        assert hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == row['git_blob'], name
        if existing_physical:
            assert observed == row['physical'], name
        output[name] = {key: row[key] for key in ('bytes', 'sha256', 'git_blob', 'mode')}
        output[name]['physical'] = observed
    return output, directories

def main():
    assert len(sys.argv) == 2 and len(sys.argv[1]) == 64
    assert all(c in '0123456789abcdef' for c in sys.argv[1])
    began = time.monotonic(); deadline = began + 1200
    OUT.mkdir(mode=0o700); (OUT / 'logs').mkdir(mode=0o700)
    report = {'schema': 'hepta.audit.runtime767-ai395-source-materialization.v1',
              'status': 'PREPARING', 'source_root': str(REPO),
              'reference_commit': REFERENCE_COMMIT, 'reference_tree': REFERENCE_TREE,
              'parents': [REFERENCE_COMMIT], 'commands': [],
              'qualification_budget_seconds': 1200,
              'expected_preparer_sha256': sys.argv[1],
              'claims': {'source_preparation_only': True,
                         'actual_existing_commit_imported_not_recreated': True,
                         'public_ref_changed': False,
                         'desktop_physical_manifest_reused_as_AI_identity': False,
                         'historical_original600_qualified': False,
                         'rust_release_qualified': False,
                         'native_workspace_campaign_qualified': False,
                         'default_main_or_production_changed': False}}
    owner = None; namespace = None; before = None; current = None
    snapshots = {}; directory_snapshots = {}; final_git = {}
    def save():
        put(OUT / 'RESULT.json', report)
    def bind(path, expected):
        assert str(path) not in snapshots
        raw, physical = take(path)
        assert pin(raw) == expected, str(path)
        snapshots[str(path)] = (raw, physical)
        return raw
    def complete(value):
        assert value['complete'] is True and value['observed_echild'] is True
        assert value['cleanup_budget_seconds'] == 3
        for name in ('errors', 'live_children_killed', 'remaining_direct_children', 'interrupted_signals'):
            assert value[name] == []
        assert value['external_operator_unit_cleanup_required'] is False
    def raw_identity(raw):
        assert b'\n\n' in raw
        lines = raw.split(b'\n\n', 1)[0].decode('utf-8').splitlines()
        trees = [line[5:] for line in lines if line.startswith('tree ')]
        parents = [line[7:] for line in lines if line.startswith('parent ')]
        assert len(trees) == 1
        return {'commit': hashlib.sha1(b'commit ' + str(len(raw)).encode() + b'\0' + raw).hexdigest(),
                'tree': trees[0], 'parents': parents}
    def run(label, args, *, root=REPO):
        assert time.monotonic() < deadline
        row = {'label': label, 'args': args}; report['commands'].append(row)
        start = time.monotonic()
        log = OUT / 'logs' / (label + '.log')
        try:
            with log.open('xb') as stream:
                namespace['run_owned_workflow_step'](owner, args, cwd=root, env=ENV,
                    stdout=stream, stderr=subprocess.STDOUT, deadline=deadline, row=row)
        finally:
            row['wall_seconds'] = time.monotonic() - start
            if log.exists():
                raw, _ = take(log); row['log'] = pin(raw)
            save()
        complete(row['process_ownership'])
        return raw
    def git(label, *args, root=REPO):
        return run(label, ['git', '--no-replace-objects', '-C', str(root), *args], root=root)
    save()
    try:
        myself, self_physical = take(pathlib.Path(__file__))
        assert pin(myself)['sha256'] == sys.argv[1]
        snapshots[str(pathlib.Path(__file__))] = (myself, self_physical)
        assert sys.version_info[:3] == (3, 12, 14)
        report['python'] = {'version': sys.version, 'executable': sys.executable}
        owner_raw = bind(OWNER, OWNER_PIN)
        namespace = {'__name__': 'runtime767_source_process_owner', '__file__': str(OWNER)}
        exec(compile(owner_raw, str(OWNER), 'exec', dont_inherit=True), namespace)
        owner = namespace['WorkflowProcessOwner']()
        inputs = {name: bind(INPUT_DIR / name, expected) for name, expected in PACKET_PINS.items()}
        supplied = json.loads(inputs['DESKTOP-SOURCE-RESULT.json'])
        assert supplied['status'] == 'READY_PRIVATE_FINAL_RUNTIME_SOURCE'
        assert (supplied['commit'], supplied['tree'], supplied['parents']) == (COMMIT, TREE, [REFERENCE_COMMIT])
        assert (supplied['reference_commit'], supplied['reference_tree']) == (REFERENCE_COMMIT, REFERENCE_TREE)
        assert supplied['files'] == 30976 and supplied['bytes'] == 1222398886
        for field in ('inputs_unchanged', 'terminal_complete_successor_source_unchanged',
                      'reference_source_and_metadata_unchanged', 'complete_tree_modes_and_full_bytes_verified',
                      'source_two_complete_physical_captures_identical'):
            assert supplied[field] is True
        for field in ('process_cleanup_before_source_reread', 'terminal_process_ownership'):
            complete(supplied[field])
        for command in supplied['commands']:
            assert command['exit_code'] == 0
            complete(command['process_ownership'])
        new_raw = inputs['COMMIT.raw']
        assert raw_identity(new_raw) == {'commit': COMMIT, 'tree': TREE, 'parents': [REFERENCE_COMMIT]}
        assert pin(new_raw) == supplied['raw_commit']
        assert supplied['pair_binding']['hepta_source'] == SOURCE_IDENTITY
        assert supplied['pair_binding']['bootstrap_distribution'] == DISTRIBUTION_IDENTITY
        assert supplied['pair_binding']['catalog_sha256'] == CATALOG_SHA256
        report['desktop_source_preparation'] = PACKET_PINS['DESKTOP-SOURCE-RESULT.json']
        report['desktop_source_manifest_reference_only'] = supplied['input_manifest']
        report['pair_binding'] = supplied['pair_binding']

        old_report_raw = bind(OLD_OUT / 'RESULT.json', REFERENCE_RESULT_PIN)
        old_report = json.loads(old_report_raw)
        assert old_report['status'] == 'READY_PRIVATE_FINAL_RUNTIME_SOURCE'
        assert (old_report['commit'], old_report['tree'], old_report['parents']) == (REFERENCE_COMMIT, REFERENCE_TREE, REFERENCE_PARENTS)
        for field in ('source_two_complete_physical_captures_identical',
                      'complete_tree_modes_and_full_bytes_verified', 'reference_source_and_metadata_unchanged'):
            assert old_report[field] is True
        for field in ('process_cleanup_before_source_reread', 'terminal_process_ownership'):
            complete(old_report[field])
        old_manifest_raw = bind(OLD_OUT / 'INPUTS.json', REFERENCE_MAP_PIN)
        assert pin(old_manifest_raw) == old_report['input_manifest']
        expected = json.loads(old_manifest_raw)
        assert len(expected) == 30976 and sum(row['bytes'] for row in expected.values()) == 1222398886
        old_raw = bind(OLD_OUT / 'COMMIT.raw', REFERENCE_RAW_PIN)
        assert raw_identity(old_raw) == {'commit': REFERENCE_COMMIT, 'tree': REFERENCE_TREE, 'parents': REFERENCE_PARENTS}
        old_shallow = bind(OLD / '.git/shallow', SHALLOW_PIN)
        assert sorted(old_shallow.decode().splitlines()) == sorted(SHALLOW_BOUNDARIES)
        for object_root, expected_alternates, expected_pin in OBJECT_STORES:
            assert object_root.is_absolute() and object_root.is_relative_to(BASE)
            assert object_root.resolve() == object_root and object_root.is_dir()
            directory_snapshots[str(object_root)] = identity(object_root.lstat())
            raw = bind(object_root / 'info/alternates', expected_pin)
            assert raw == expected_alternates
        flattened = b''.join((str(path) + '\n').encode() for path, _, _ in reversed(OBJECT_STORES))
        report['object_store_binding'] = {
            'six_exact_existing_stores_flattened_deepest_first': True,
            'old_object_stores_modified': False,
            'flattened_alternates': pin(flattened),
            'source_paths': [str(path) for path, _, _ in OBJECT_STORES]}

        before = capture(OLD, expected, existing_physical=True)
        assert git('baseline-HEAD', 'rev-parse', 'HEAD', root=OLD).decode().strip() == REFERENCE_COMMIT
        assert git('baseline-tree', 'rev-parse', 'HEAD^{tree}', root=OLD).decode().strip() == REFERENCE_TREE
        assert not git('baseline-clean', 'status', '--porcelain', '--untracked-files=all', root=OLD).strip()
        for name in ('HEAD', 'config', 'index'):
            path = OLD / '.git' / name
            raw, observed = take(path); snapshots[str(path)] = (raw, observed)
        assert snapshots[str(OLD / '.git/HEAD')][0] == (REFERENCE_COMMIT + '\n').encode()
        report['reference_preparation'] = REFERENCE_RESULT_PIN
        report['reference_manifest'] = REFERENCE_MAP_PIN
        report['reference_before'] = {'files': len(expected), 'bytes': sum(row['bytes'] for row in expected.values()),
            'physical_manifest': pin((json.dumps(before[0], sort_keys=True, indent=2) + '\n').encode())}
        run('init-private-final-repository', ['git', 'init', '--quiet', str(REPO)], root=OUT)
        (REPO / '.git/objects/info/alternates').write_bytes(flattened)
        (REPO / '.git/shallow').write_bytes(old_shallow)
        report['copied_actual_shallow_boundary'] = {'commits': sorted(SHALLOW_BOUNDARIES), **pin(old_shallow)}
        git('checkout-exact-baseline', 'checkout', '--detach', REFERENCE_COMMIT)
        updated = {name: dict(row) for name, row in expected.items()}
        report['tuple_changes'] = {}
        for name in TUPLE_PATHS:
            old_tuple, _ = take(REPO / name)
            new_tuple = inputs[pathlib.Path(name).name]
            assert pin(old_tuple) == OLD_TUPLE_PINS[name]
            assert pin(new_tuple) == PACKET_PINS[pathlib.Path(name).name]
            assert supplied['tuple_changes'][name] == {'before': pin(old_tuple), 'after': pin(new_tuple)}
            old_value, new_value = json.loads(old_tuple), json.loads(new_tuple)
            if name.endswith('hia-common-source-tuple.json'):
                assert old_value['historical_references'] == new_value['historical_references']
                assert old_tuple.split(b'  "historical_references": ', 1)[1] == new_tuple.split(b'  "historical_references": ', 1)[1]
                assert new_value['current']['hepta_source'] == {
                    'commit': SOURCE_IDENTITY['commit'], 'tree': SOURCE_IDENTITY['tree'], 'catalog_sha256': CATALOG_SHA256}
                assert new_value['current']['bootstrap_distribution'] == {
                    'commit': COMMIT_DISTRIBUTION, 'tree': DISTRIBUTION_IDENTITY['tree'], 'parent': SOURCE_IDENTITY['commit']}
            else:
                assert new_value['hepta'] == {'commit': COMMIT_DISTRIBUTION,
                    'tree': DISTRIBUTION_IDENTITY['tree'], 'catalog_sha256': CATALOG_SHA256}
            (REPO / name).write_bytes(new_tuple)
            updated[name].update(bytes=len(new_tuple), sha256=pin(new_tuple)['sha256'],
                git_blob=hashlib.sha1(b'blob ' + str(len(new_tuple)).encode() + b'\0' + new_tuple).hexdigest())
            report['tuple_changes'][name] = {'before': pin(old_tuple), 'after': pin(new_tuple)}
        git('stage-exact-two-tuple-delta', 'add', '--', *sorted(TUPLE_PATHS))
        assert git('verify-changed-paths', 'diff', '--cached', '--name-only', REFERENCE_COMMIT).decode().splitlines() == sorted(TUPLE_PATHS)
        assert git('write-final-tree', 'write-tree').decode().strip() == TREE
        # Import the exact already-created private commit object. No timestamp,
        # author, parent, commit-message generation or public ref is changed.
        assert git('import-exact-existing-raw-commit', 'hash-object', '-t', 'commit', '-w', str(INPUT_DIR / 'COMMIT.raw')).decode().strip() == COMMIT
        git('checkout-final-identity', 'checkout', '--detach', COMMIT)
        observed_raw = git('read-final-raw-commit', 'cat-file', 'commit', COMMIT)
        assert observed_raw == new_raw
        (OUT / 'COMMIT.raw').write_bytes(observed_raw)
        raw_tree = git('read-final-complete-tree', 'ls-tree', '-rz', COMMIT)
        tree_map = {}
        for line in raw_tree.split(b'\0'):
            if not line:
                continue
            metadata, path = line.split(b'\t', 1)
            mode, kind, oid = metadata.decode().split()
            name = path.decode('utf-8')
            assert kind == 'blob' and name not in tree_map
            tree_map[name] = {'mode': mode, 'git_blob': oid}
        assert tree_map == {name: {key: row[key] for key in ('mode', 'git_blob')} for name, row in updated.items()}
        assert len(tree_map) == 30976
        normalized_modes = []
        for name, row in updated.items():
            value, observed = take(REPO / name)
            assert pin(value) == {key: row[key] for key in ('bytes', 'sha256')}
            assert hashlib.sha1(b'blob ' + str(len(value)).encode() + b'\0' + value).hexdigest() == row['git_blob']
            expected_mode = int(row['mode'][-3:], 8)
            if stat.S_IMODE(observed[3]) != expected_mode:
                normalized_modes.append({'path': name, 'before': stat.S_IMODE(observed[3]), 'after': expected_mode})
                os.chmod(REPO / name, expected_mode, follow_symlinks=False)
        report['mode_normalization_after_full_byte_and_git_blob_verification'] = normalized_modes
        current = capture(REPO, updated, existing_physical=False)
        old_inodes = {tuple(row['physical'][:2]) for row in before[0].values()}
        new_inodes = {tuple(row['physical'][:2]) for row in current[0].values()}
        assert len(old_inodes) == len(new_inodes) == 30976 and old_inodes.isdisjoint(new_inodes)
        put(OUT / 'INPUTS.json', current[0])
        diff = git('final-two-file-diff', 'diff', '--no-ext-diff', REFERENCE_COMMIT, COMMIT, '--', *sorted(TUPLE_PATHS))
        (OUT / 'TUPLE.diff').write_bytes(diff)
        assert not git('final-clean-status', 'status', '--porcelain', '--untracked-files=all').strip()
        for name in ('HEAD', 'config', 'index', 'shallow', 'objects/info/alternates'):
            path = REPO / '.git' / name
            final_git[name] = take(path)
        assert final_git['HEAD'][0] == (COMMIT + '\n').encode()
        assert final_git['shallow'][0] == old_shallow and final_git['objects/info/alternates'][0] == flattened
        assert capture(REPO, current[0], existing_physical=True) == current
        assert len(report['commands']) == 14 and time.monotonic() < deadline
        report.update(status='READY_PRIVATE_FINAL_RUNTIME_SOURCE', commit=COMMIT, tree=TREE,
            files=len(current[0]), bytes=sum(row['bytes'] for row in current[0].values()),
            input_manifest=pin((OUT / 'INPUTS.json').read_bytes()), raw_commit=pin(observed_raw),
            tuple_diff=pin(diff), source_physical_identities_new=True,
            complete_tree_modes_and_full_bytes_verified=True, source_two_complete_physical_captures_identical=True)
    except BaseException as error:
        report['status'] = 'FAILED'
        report['error'] = {'type': type(error).__name__, 'message': str(error), 'traceback': traceback.format_exc()}
    finally:
        report['process_cleanup_before_source_reread'] = owner.finish() if owner else {'complete': False}
        try:
            if before is not None:
                assert capture(OLD, expected, existing_physical=True) == before
                report['reference_source_and_metadata_unchanged'] = True
            if current is not None:
                assert capture(REPO, current[0], existing_physical=True) == current
                for name, saved in final_git.items():
                    assert take(REPO / '.git' / name) == saved
                put(OUT / 'INPUTS_AFTER.json', current[0])
                report['terminal_input_manifest'] = pin((OUT / 'INPUTS_AFTER.json').read_bytes())
                assert report['terminal_input_manifest'] == report['input_manifest']
                report['terminal_complete_successor_source_unchanged'] = True
            for path, saved in snapshots.items():
                assert take(pathlib.Path(path)) == saved, path
            for path, saved in directory_snapshots.items():
                assert identity(pathlib.Path(path).lstat()) == saved, path
            report['inputs_unchanged'] = True
            report['original_object_store_metadata_unchanged'] = True
        except BaseException as error:
            report['status'] = 'FAILED'
            report['terminal_source_error'] = {'type': type(error).__name__, 'message': str(error), 'traceback': traceback.format_exc()}
        report['terminal_process_ownership'] = owner.finish() if owner else {'complete': False}
        try:
            for name in ('process_cleanup_before_source_reread', 'terminal_process_ownership'):
                complete(report[name])
            if owner:
                assert not owner.signals
            assert time.monotonic() <= deadline
        except BaseException as error:
            report['status'] = 'FAILED'
            report['terminal_owner_or_budget_error'] = {'type': type(error).__name__, 'message': str(error)}
        report['command_count'] = len(report['commands'])
        report['input_pins'] = {path: {'pin': pin(saved[0]), 'physical': saved[1]} for path, saved in snapshots.items()}
        report['wall_seconds'] = time.monotonic() - began
        save()
        print(json.dumps({'status': report['status'], 'commit': report.get('commit'),
                          'tree': report.get('tree'), 'result': pin((OUT / 'RESULT.json').read_bytes()),
                          'error': report.get('error')}, sort_keys=True), flush=True)
    return 0 if report['status'] == 'READY_PRIVATE_FINAL_RUNTIME_SOURCE' else 1

if __name__ == '__main__':
    sys.exit(main())
