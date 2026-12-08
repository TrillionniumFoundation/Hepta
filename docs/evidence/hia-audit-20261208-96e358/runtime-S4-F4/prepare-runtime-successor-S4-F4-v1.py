import base64, hashlib, json, os, pathlib, stat, subprocess, sys, time, traceback

BASE = pathlib.Path('/home/qq/hia-audit-96e358051fdd-runtime-ai395-campaign-v1')
OLD = BASE / 'Runtime-final-C-v1'
REPO = BASE / 'Runtime-successor-S4-F4-v1'
OUT = BASE / 'runtime-successor-S4-F4-source-v1'
REFERENCE_COMMIT = '45b28f2bdd87757f03ad1c78db82964402064398'
REFERENCE_TREE = '8f39d4fba6594f6b6a818e1aef865242d73eaf28'
PARENTS = ['45b28f2bdd87757f03ad1c78db82964402064398']
REFERENCE_PARENTS = ['512bf0a9fde9e97ba3b1c1f97e42f3481b6dbab8', '69b34953bc4fd3bedc2170374a993df08c2fad69']
OWNER = BASE / 'runtime_workflow_owner_v2.py'
TUPLE_INPUTS = {'hia-current-native-candidate.json': b'{\n  "schema": "hepta.runtime.current-native-candidate.v1",\n  "profile": "committed_seven_roots_and_derived_native_frontend",\n  "target": "linux-x86_64",\n  "hepta": {\n    "commit": "017242f1b0464149237165772a1d83fb01fbe3ca",\n    "tree": "d363c81b38d4b4ad4eb09f8cc648956382b67df1",\n    "catalog_sha256": "faa057a2318d88a0b4cd296f3eaf315c3a1dbbfd98909dc63c8bfa78a8398e74"\n  }\n}\n', 'hia-common-source-tuple.json': b'{\n  "schema": "hepta.runtime.common-native-source-tuple.v1",\n  "target": "linux-x86_64",\n  "current": {\n    "hepta_source": {\n      "commit": "17cd3de53a8da933cbe3425a3e5e11c2469c747e",\n      "tree": "af2d4aac2771c2867d3b4ab1657e191ef795f538",\n      "catalog_sha256": "faa057a2318d88a0b4cd296f3eaf315c3a1dbbfd98909dc63c8bfa78a8398e74"\n    },\n    "bootstrap_distribution": {\n      "commit": "017242f1b0464149237165772a1d83fb01fbe3ca",\n      "tree": "d363c81b38d4b4ad4eb09f8cc648956382b67df1",\n      "parent": "17cd3de53a8da933cbe3425a3e5e11c2469c747e"\n    }\n  },\n  "historical_references": [\n    {\n      "hepta_source_commit": "5622dafbcfa10ad0c6f99214994ee7dcf71523e0",\n      "bootstrap_distribution_commit": "10d5d035788cf61cad9db5cb83063d4d0e777fa7"\n    }\n  ]\n}\n'}
os.umask(0o022)
ENV = dict(os.environ)
ENV.update(PYTHONDONTWRITEBYTECODE='1', GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0', GIT_NO_LAZY_FETCH='1', LANG='C', LC_ALL='C')
for name in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES', 'GIT_CONFIG_COUNT', 'PYTHONHOME', 'PYTHONPATH', 'LD_PRELOAD'):
    ENV.pop(name, None)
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
    assert len(sys.argv) == 3 and sys.argv[1].isdigit() and len(sys.argv[2]) == 64
    reference_pin = {'bytes': int(sys.argv[1]), 'sha256': sys.argv[2]}
    OUT.mkdir(mode=0o700); (OUT / 'logs').mkdir(mode=0o700)
    began = time.monotonic(); deadline = began + 1200
    report = {'schema': 'hia.audit.final-runtime-source-preparation.v1', 'status': 'PREPARING', 'reference_commit': REFERENCE_COMMIT, 'reference_tree': REFERENCE_TREE, 'parents': PARENTS, 'commands': [], 'claims': {'source_preparation_only': True, 'historical_original600_qualified': False, 'rust_release_qualified': False, 'native_workspace_campaign_qualified': False, 'default_main_changed': False}}
    owner = None; before = None
    def save():
        put(OUT / 'RESULT.json', report)
    def run(label, args, *, root=REPO):
        row = {'label': label, 'args': args}; report['commands'].append(row)
        start = time.monotonic()
        with (OUT / 'logs' / (label + '.log')).open('wb') as stream:
            try:
                namespace['run_owned_workflow_step'](owner, args, cwd=root, env=ENV, stdout=stream, stderr=subprocess.STDOUT, deadline=deadline, row=row)
            finally:
                row['wall_seconds'] = time.monotonic() - start
        raw = (OUT / 'logs' / (label + '.log')).read_bytes(); row['log'] = pin(raw); save()
        return raw
    def git(label, *args, root=REPO):
        return run(label, ['git', '--no-replace-objects', '-C', str(root), *args], root=root)
    save()
    try:
        owner_raw, _ = take(OWNER)
        assert pin(owner_raw) == {'bytes': 7896, 'sha256': '62f703626faf526b1c8adf642b6706318343e0734f2d28b74659c21f582a3f3f'}
        namespace = {'__name__': 'final_runtime_source_owner', '__file__': str(OWNER)}
        exec(compile(owner_raw, str(OWNER), 'exec', dont_inherit=True), namespace)
        owner = namespace['WorkflowProcessOwner']()
        old_report_raw, old_report_id = take(BASE / 'final-C-source-v1/RESULT.json')
        assert pin(old_report_raw) == reference_pin
        old_report = json.loads(old_report_raw)
        assert old_report['status'] == 'READY_PRIVATE_FINAL_RUNTIME_SOURCE'
        assert old_report['commit'] == REFERENCE_COMMIT and old_report['tree'] == REFERENCE_TREE and old_report['parents'] == REFERENCE_PARENTS
        assert old_report['source_two_complete_physical_captures_identical'] is True and old_report['complete_tree_modes_and_full_bytes_verified'] is True
        assert old_report['reference_source_and_metadata_unchanged'] is True
        for field in ('process_cleanup_before_source_reread', 'terminal_process_ownership'):
            assert old_report[field]['complete'] and not old_report[field]['live_children_killed']
        old_manifest_raw, old_manifest_id = take(BASE / 'final-C-source-v1/INPUTS.json')
        assert pin(old_manifest_raw) == old_report['input_manifest']
        expected = json.loads(old_manifest_raw)
        assert len(expected) == 30976 and sum(row['bytes'] for row in expected.values()) == 1222398886
        before = capture(OLD, expected, existing_physical=True)
        assert git('baseline-HEAD', 'rev-parse', 'HEAD', root=OLD).decode().strip() == REFERENCE_COMMIT
        assert git('baseline-tree', 'rev-parse', 'HEAD^{tree}', root=OLD).decode().strip() == REFERENCE_TREE
        assert not git('baseline-clean', 'status', '--porcelain', '--untracked-files=all', root=OLD).strip()
        report['reference_preparation'] = reference_pin
        report['reference_manifest'] = pin(old_manifest_raw)
        report['reference_before'] = {'files': len(expected), 'bytes': sum(row['bytes'] for row in expected.values()), 'physical_manifest': pin((json.dumps(before[0], sort_keys=True, indent=2) + '\n').encode())}
        run('init-private-final-repository', ['git', 'init', '--quiet', str(REPO)], root=OUT)
        (REPO / '.git/objects/info/alternates').write_text(str(OLD / '.git/objects') + '\n')
        shallow = (OLD / '.git/shallow').read_bytes()
        assert sorted(shallow.decode().splitlines()) == sorted(REFERENCE_PARENTS)
        report['copied_actual_shallow_boundary'] = {'commits': sorted(shallow.decode().splitlines()), **pin(shallow)}
        (REPO / '.git/shallow').write_bytes(shallow)
        git('checkout-exact-baseline', 'checkout', '--detach', REFERENCE_COMMIT)
        candidates = {'.github/hia-current-native-candidate.json': ('d98d4d6b5aa36628ba270476001730986d8d96e8eb2ee0697a2c30ae46034212', 'ddb225aa5e63f2f4fd33f849669c1664003ba8373ecb9dbdb8fc8c2c17bc6aff', 375), '.github/hia-common-source-tuple.json': ('793cad8925bca45d2475300ab0fe83e55e0ac76adfb1415c1b7627d2d18402e0', '71936e94e76748d295aeff01570cd1d64fae9e26ed16e99430f6422e37991067', 764)}
        report['tuple_changes'] = {}
        updated = {name: dict(row) for name, row in expected.items()}
        for name, (old_sha, new_sha, count) in candidates.items():
            old_raw, _ = take(REPO / name)
            new_raw = TUPLE_INPUTS[pathlib.Path(name).name]
            assert pin(old_raw) == {'bytes': count, 'sha256': old_sha}
            assert pin(new_raw) == {'bytes': count, 'sha256': new_sha}
            old_value, new_value = json.loads(old_raw), json.loads(new_raw)
            if name.endswith('hia-common-source-tuple.json'):
                assert old_value['historical_references'] == new_value['historical_references']
                assert old_raw.split(b'  "historical_references": ', 1)[1] == new_raw.split(b'  "historical_references": ', 1)[1]
            (REPO / name).write_bytes(new_raw)
            updated[name].update(bytes=len(new_raw), sha256=new_sha, git_blob=hashlib.sha1(b'blob ' + str(len(new_raw)).encode() + b'\0' + new_raw).hexdigest())
            report['tuple_changes'][name] = {'before': pin(old_raw), 'after': pin(new_raw)}
        git('stage-exact-two-tuple-delta', 'add', '--', *sorted(candidates))
        changed = git('verify-changed-paths', 'diff', '--cached', '--name-only', REFERENCE_COMMIT).decode().splitlines()
        assert changed == sorted(candidates)
        tree = git('write-final-tree', 'write-tree').decode().strip()
        message = OUT / 'COMMIT_MESSAGE.txt'
        message.write_text('Bind current Runtime to Hepta S4/F4\n\nPreserve the complete current Runtime safety, source-custody and workspace implementation.\nUpdate only the two current tuple declarations relative to 45b28f2bdd87757f03ad1c78db82964402064398.\nRetain the complete historical reference bytes.\nSource S4 17cd3de53a8da933cbe3425a3e5e11c2469c747e.\nDerived distribution F4 017242f1b0464149237165772a1d83fb01fbe3ca.\n')
        commit = git('create-normal-single-parent-successor', '-c', 'user.name=Codex', '-c', 'user.email=codex@openai.com', '-c', 'commit.gpgsign=false', 'commit-tree', tree, '-p', PARENTS[0], '-F', str(message)).decode().strip()
        git('checkout-final-identity', 'checkout', '--detach', commit)
        raw_commit = git('read-final-raw-commit', 'cat-file', 'commit', commit)
        assert hashlib.sha1(b'commit ' + str(len(raw_commit)).encode() + b'\0' + raw_commit).hexdigest() == commit
        headers = raw_commit.split(b'\n\n', 1)[0].decode().splitlines()
        assert [line[5:] for line in headers if line.startswith('tree ')] == [tree]
        assert [line[7:] for line in headers if line.startswith('parent ')] == PARENTS
        (OUT / 'COMMIT.raw').write_bytes(raw_commit)
        raw_tree = git('read-final-complete-tree', 'ls-tree', '-rz', commit)
        tree_map = {}
        for line in raw_tree.split(b'\0'):
            if not line: continue
            meta, path = line.split(b'\t', 1); mode, kind, oid = meta.decode().split()
            assert kind == 'blob'
            tree_map[path.decode()] = {'mode': mode, 'git_blob': oid}
        assert tree_map == {name: {key: row[key] for key in ('mode', 'git_blob')} for name, row in updated.items()}
        for name, row in updated.items():
            value, info = take(REPO / name)
            assert pin(value) == {key: row[key] for key in ('bytes', 'sha256')}
            if stat.S_IMODE(info[3]) != int(row['mode'][-3:], 8):
                os.chmod(REPO / name, int(row['mode'][-3:], 8), follow_symlinks=False)
        current = capture(REPO, updated, existing_physical=False)
        put(OUT / 'INPUTS.json', current[0])
        (OUT / 'TUPLE.diff').write_bytes(git('final-two-file-diff', 'diff', '--no-ext-diff', REFERENCE_COMMIT, commit, '--', *sorted(candidates)))
        assert not git('final-clean-status', 'status', '--porcelain', '--untracked-files=all').strip()
        assert capture(REPO, current[0], existing_physical=True) == current
        assert time.monotonic() <= deadline
        report.update(status='READY_PRIVATE_FINAL_RUNTIME_SOURCE', commit=commit, tree=tree, files=len(current[0]), bytes=sum(row['bytes'] for row in current[0].values()), input_manifest=pin((OUT / 'INPUTS.json').read_bytes()), raw_commit=pin(raw_commit), tuple_diff=pin((OUT / 'TUPLE.diff').read_bytes()), complete_tree_modes_and_full_bytes_verified=True, source_two_complete_physical_captures_identical=True)
    except BaseException as error:
        report['status'] = 'FAILED'; report['error'] = {'type': type(error).__name__, 'message': str(error), 'traceback': traceback.format_exc()}
    finally:
        report['process_cleanup_before_source_reread'] = owner.finish() if owner else {'complete': False}
        try:
            if before is not None:
                assert capture(OLD, expected, existing_physical=True) == before
                assert take(BASE / 'final-C-source-v1/RESULT.json') == (old_report_raw, old_report_id)
                assert take(BASE / 'final-C-source-v1/INPUTS.json') == (old_manifest_raw, old_manifest_id)
                report['reference_source_and_metadata_unchanged'] = True
        except BaseException as error:
            report['status'] = 'FAILED'; report['reference_terminal_error'] = {'type': type(error).__name__, 'message': str(error)}
        report['terminal_process_ownership'] = owner.finish() if owner else {'complete': False}
        for key in ('process_cleanup_before_source_reread', 'terminal_process_ownership'):
            if not report[key]['complete'] or report[key].get('live_children_killed'):
                report['status'] = 'FAILED'
        if owner and owner.signals:
            report['status'] = 'FAILED'
        report['wall_seconds'] = time.monotonic() - began
        save()
        print(json.dumps({'status': report['status'], 'commit': report.get('commit'), 'tree': report.get('tree'), 'result': pin((OUT / 'RESULT.json').read_bytes()), 'error': report.get('error')}, sort_keys=True), flush=True)
    return 0 if report['status'] == 'READY_PRIVATE_FINAL_RUNTIME_SOURCE' else 1

if __name__ == '__main__':
    sys.exit(main())
