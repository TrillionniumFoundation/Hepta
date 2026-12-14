"""Read and retain one completed preparation; never execute a product or author.

The original outer observer remains FAILED.  This separate record establishes
the exact complete output set and constructs a Git tree in a new private store.
"""
from pathlib import Path
import ast
import gzip
import hashlib
import json
import os
import stat
import subprocess
import sys
import time
import traceback
import zipfile

BASE = Path('/home/qq/hia-audit-38b4-20261213/hepta-full-composition-38b4-v1')
SOURCE = BASE / 'current-ndu-profile-3662-normal-source-v1'
ORIGINAL = BASE / 'current-ndu-profile-3662-normal-observation-v1'
PREPARATION = BASE / 'current-ndu-profile-3662-normal-preparation-v1'
OUT = BASE / 'current-ndu-profile-3662-output-custody-v3'
HEAD = '3662ec768295261dda7d55d970f80a5241248188'
TREE = '7c342c0a3d7b157f2011229ee8e57cd5bf1a8d5e'
OUTER_PIN = (47449, 'a581c2cd7b1ceb7b314dc8093b0397380bea4c1447f5a2f1c2726ef5910c3b91')
INNER_PIN = (43563, '226e5adee7af9a7b97d4c73ea6dfbf294445649b46da1dcbd9e15885801f4d58')
DRIVER_PIN = (18094, 'af420319029efed6851737bbf019ff5f777b0ca57c1799c272ae2edf61a776b8')
DEVELOPMENT_OUTPUTS = (
    'examples/hia_bootstrap/cold_build_plans/build-plan.json',
    'examples/hia_bootstrap/cold_plans/reference-core.json',
    'examples/hia_bootstrap/cold_report_admit.hepta',
)
LABELS = (
    'release-source-dependencies', 'release-stage-recipes',
    'worker-native-authority', 'source-qualification-phases',
    'native-contract-producer', 'worker-native-authority-check',
    'source_release_cold_admit-check', 'cold_report_admit-check',
    'release-stage-recipes-check', 'source-qualification-phases-check',
    'release-contract-check',
)
SOURCE_WRITERS = (
    'tools/hia_native_cold_prepare.py',
    'tools/generate_hia_cold_source_phase_plans.py',
    'tools/hia_native_prepare_process.py',
    'tools/hia_selfhost_process_owner.py',
)

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def blob(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()

def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()

def stamp(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns,
            info.st_ctime_ns, info.st_mode, info.st_nlink)

def read(path, *, expected=None, keep=True):
    path = Path(path)
    assert path.is_absolute() and not any(p.is_symlink() for p in (path, *path.parents)), path
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    try:
        first = os.fstat(fd)
        assert stat.S_ISREG(first.st_mode) and first.st_nlink == 1, path
        digest = hashlib.sha256()
        git_digest = hashlib.sha1(b'blob ' + str(first.st_size).encode() + b'\0')
        parts, count = [], 0
        while True:
            part = os.read(fd, 1024 * 1024)
            if not part:
                break
            count += len(part)
            assert count <= first.st_size, path
            digest.update(part)
            git_digest.update(part)
            if keep:
                parts.append(part)
        last = os.fstat(fd)
        assert count == first.st_size and stamp(first) == stamp(last) == stamp(path.lstat()), path
        record = {'bytes': count, 'sha256': digest.hexdigest(), 'git_blob': git_digest.hexdigest(),
                  'mode': '100755' if stat.S_IMODE(last.st_mode) == 0o755 else '100644',
                  'physical_stamp': list(stamp(last))}
        if expected is not None:
            if isinstance(expected, tuple):
                assert (record['bytes'], record['sha256']) == expected, path
            else:
                assert all(record[k] == expected[k] for k in ('bytes', 'sha256')), path
        return b''.join(parts) if keep else None, record
    finally:
        os.close(fd)

ENV = dict(os.environ)
ENV.update(GIT_OPTIONAL_LOCKS='0', GIT_NO_LAZY_FETCH='1', GIT_TERMINAL_PROMPT='0',
           GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL='/dev/null')
for variable in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_OBJECT_DIRECTORY',
                 'GIT_ALTERNATE_OBJECT_DIRECTORIES'):
    ENV.pop(variable, None)

def git(directory, *args, data=None, index=None):
    environment = dict(ENV)
    if index is not None:
        environment['GIT_INDEX_FILE'] = str(index)
    result = subprocess.run(['/usr/bin/git', '--no-replace-objects', '-C', str(directory), *args],
        input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=environment, timeout=30)
    assert result.returncode == 0, (args, result.stderr.decode(errors='replace'))
    return result.stdout

def state():
    return {'head': git(SOURCE, 'rev-parse', 'HEAD').decode().strip(),
            'head_tree': git(SOURCE, 'rev-parse', 'HEAD^{tree}').decode().strip(),
            'index': pin(git(SOURCE, 'ls-files', '--stage', '-z')),
            'status': git(SOURCE, 'status', '--porcelain=v1').decode()}

def capture(expected):
    rows = []
    for wanted in expected:
        _, actual = read(SOURCE / wanted['path'], keep=False)
        assert stat.S_IMODE(actual['physical_stamp'][5]) == (0o755 if wanted['mode'] == '100755' else 0o644)
        row = {key: actual[key] for key in ('bytes', 'sha256', 'git_blob', 'mode')}
        row['path'] = wanted['path']
        assert row == wanted, wanted['path']
        rows.append(row)
    assert not git(SOURCE, 'ls-files', '--others', '-z')
    assert len(rows) == 11227 and sum(row['bytes'] for row in rows) == 703562568
    return rows

assert not OUT.exists()
os.umask(0o022)
OUT.mkdir(mode=0o700)
started = time.monotonic()
assert 24 in os.sched_getaffinity(0)
os.sched_setaffinity(0, {24})
members, custody = {}, {}
report = {'schema': 'hepta.audit.completed-native-preparation-output-custody.v1',
    'status': 'RUNNING', 'source': str(SOURCE), 'source_head': HEAD,
    'before_source_tree': TREE, 'original_outer_job': '1a275de5f98-10ced-1aa95',
    'original_outer_status': 'FAIL', 'original_outer_exit_code': 1,
    'original_inner_status': 'PASS', 'normal_preparation_reexecuted': False,
    'product_or_author_executed': False, 'whole_cold_qualified': False,
    'whole_native_delivery_qualified': False, 'prior_qualification_transferred': False}

def retain(name, path, expected=None):
    assert name not in members and not name.startswith('/') and '..' not in Path(name).parts
    raw, observed = read(path, expected=expected)
    members[name] = raw
    custody[name] = {'original_path': str(path), **observed}
    return raw

try:
    members['AUDIT/CUSTODY_DRIVER.py'] = Path(__file__).read_bytes()
    terminal_raw = Path(__file__).with_suffix('.terminal.json').read_bytes()
    assert pin(terminal_raw) == {'bytes': 728, 'sha256': '5aefe7a3e32c1a42ba014e90855ac57fef1a70b3a23ace7131fcf610d78440e8'}
    terminal = json.loads(terminal_raw)
    assert terminal['job_id'] == report['original_outer_job'] and terminal['state'] == 'failed'
    assert terminal['exit_code'] == 1 and not terminal['timed_out']
    assert terminal['output_complete'] and terminal['output_durable'] and terminal['terminal_publication_confirmed']
    members['ORIGINAL/authoritative-terminal.json'] = terminal_raw
    fence_raw = Path(__file__).with_suffix('.fence.json').read_bytes()
    fence = json.loads(fence_raw)
    assert fence['job_id'] == '1a275f4f66c-10ced-1ab74'
    assert fence['request_digest'] == 'e2e1ab5faa9ec88ac61e0cf310fe51ad1a03dc0d09a3d918d3b77ad869fc03cd'
    assert fence['future_original_launch_fenced'] and fence['original_request_must_not_be_replayed']
    assert fence['historical_execution_outcome'] == 'unknown'
    members['PRIOR_UNKNOWN/management-fence-result.json'] = fence_raw
    report['prior_readonly_v2'] = {'job_id': fence['job_id'], 'historical_execution_outcome': 'unknown', 'future_original_launch_fenced': True, 'management_fence_sha256': fence['fence_sha256']}
    outer_raw = retain('ORIGINAL/outer/RESULT.json', ORIGINAL / 'RESULT.json', OUTER_PIN)
    inner_raw = retain('ORIGINAL/preparation/report.json', PREPARATION / 'report.json', INNER_PIN)
    outer, inner = json.loads(outer_raw), json.loads(inner_raw)
    assert outer['status'] == 'FAIL' and outer['inner_preparation_passed'] and inner['passed']
    assert outer['postflight_errors'] == [{'phase': 'complete-source-after', 'error': 'AssertionError()'}]
    assert outer['all_changes_within_original_native_prepare_outputs'] is False
    assert outer['head_index_unchanged'] and outer['authority_unchanged'] and outer['preseed_unchanged'] and outer['donor_unchanged']
    assert outer['source'] == inner['source'] == str(SOURCE)
    assert inner['base_commit'] == outer['source_head'] == HEAD
    assert inner['ndu_construction_profile'] == outer['ndu_construction_profile'] == 'current-composition-ndu-v1'
    assert inner['source_count'] == 1913 and inner['phase_count'] == 60 and inner['plan_regeneration_twice_exact']
    assert not inner['whole_cold_qualified'] and not inner['whole_native_delivery_qualified']
    assert not inner['target_or_successor_compiler_used']
    assert len(outer['calls']) == 1
    top_call = outer['calls'][0]
    assert top_call['returncode'] == 0 and not top_call['timed_out']
    assert top_call['leader_reaped'] and top_call['process_group_absent'] and top_call['echild']
    retain('ORIGINAL/outer/stdout', ORIGINAL / 'stdout', top_call['stdout'])
    retain('ORIGINAL/outer/stderr', ORIGINAL / 'stderr', top_call['stderr'])
    retain('ORIGINAL/outer/DRIVER.py', ORIGINAL / 'DRIVER.py', DRIVER_PIN)
    maps = {}
    for key in ('source_before', 'source_after'):
        detail = outer[key]
        assert detail['files'] == 11227 and detail['errors'] == [] and detail['unknown'] == []
        compressed = retain('ORIGINAL/outer/' + detail['path'], ORIGINAL / detail['path'])
        raw = gzip.decompress(compressed)
        assert pin(raw) == {field: detail[field] for field in ('bytes', 'sha256')}
        maps[key] = json.loads(raw)
        assert len(maps[key]) == 11227 and sum(row['bytes'] for row in maps[key]) == detail['source_bytes']
    before, after = maps['source_before'], maps['source_after']
    assert [row['path'] for row in before] == [row['path'] for row in after]
    actual_changes = [{'path': a['path'], 'before': b, 'after': a} for b, a in zip(before, after) if a != b]
    assert actual_changes == outer['changed_sources'] and len(actual_changes) == 23
    indexed_after = {row['path']: row for row in after}
    report['state_before_readback'] = state()
    assert report['state_before_readback'] == outer['state_after']
    assert report['state_before_readback']['head'] == HEAD and report['state_before_readback']['head_tree'] == TREE
    capture(after)
    authority_raw, authority_info = read(SOURCE / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json', expected=inner['source_authority'])
    authority = json.loads(authority_raw)
    assert set(authority) == {'schema', 'paths'} and len(authority['paths']) == 1913
    assert authority['paths'] == sorted(set(authority['paths']))
    native = [row['path'] for row in actual_changes if row['path'] in authority['paths']]
    development = [row['path'] for row in actual_changes if row['path'] not in authority['paths']]
    assert native == inner['changed_sources'] and len(native) == 20
    assert development == list(DEVELOPMENT_OUTPUTS)
    assert inner['changed_development_artifacts'] == [DEVELOPMENT_OUTPUTS[0]]
    assert set(row['path'] for row in actual_changes) == set(native) | set(DEVELOPMENT_OUTPUTS)
    for row in actual_changes:
        path = row['path']
        retain('GENERATED/' + path, SOURCE / path, row['after'])
    assert members['GENERATED/examples/hia_bootstrap/cold_report_admit.hepta'] == members['GENERATED/examples/hia_bootstrap/source_release_cold_admit.hepta']
    writer_records = {}
    for path in SOURCE_WRITERS:
        raw = retain('SOURCE/' + path, SOURCE / path, indexed_after[path])
        writer_records[path] = {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(), 'git_blob': blob(raw)}
    phase_tree = ast.parse(members['SOURCE/tools/generate_hia_cold_source_phase_plans.py'])
    phase_functions = {node.name: node for node in phase_tree.body if isinstance(node, ast.FunctionDef)}
    assert {'source_outputs', 'generate'} <= phase_functions.keys()
    preparation_tree = ast.parse(members['SOURCE/tools/hia_native_cold_prepare.py'])
    pairs = [node for node in ast.walk(preparation_tree) if isinstance(node, ast.For)
             and isinstance(node.iter, ast.Tuple) and all(isinstance(x, ast.Constant) for x in node.iter.elts)
             and tuple(x.value for x in node.iter.elts) == ('cold_report_admit', 'source_release_cold_admit')]
    assert len(pairs) == 1
    process_tree = ast.parse(members['SOURCE/tools/hia_native_prepare_process.py'])
    stdin_function = next(node for node in process_tree.body if isinstance(node, ast.FunctionDef) and node.name == '_stdin_command')
    stdin_template = next(node.value.value for node in stdin_function.body if isinstance(node, ast.Assign)
                          and any(isinstance(t, ast.Name) and t.id == 'code' for t in node.targets)
                          and isinstance(node.value, ast.Constant))
    owner_pin = pin(members['SOURCE/tools/hia_selfhost_process_owner.py'])
    assert [call['label'] for call in inner['calls']] == list(LABELS)
    call_records, environment_keys = [], set()
    for call in inner['calls']:
        label, own = call['label'], call['process_ownership']
        assert call['returncode'] == 0 and own['returncode'] == 0 and own['supervisor_returncode'] == 0
        assert own['preparation_completed'] and own['status'] == 'OWNED_PROCESS_COMPLETED'
        assert not own['timed_out'] and own['exit_observed_before_deadline']
        assert own['cleanup']['complete'] and own['cleanup']['observed_echild'] and own['cleanup']['leader_reaped']
        assert own['cleanup']['remaining_direct_children'] == [] and own['cleanup']['errors'] == []
        assert own['terminated_descendants'] == 0 and own['cleanup_seconds'] == 3
        assert own['historical_descendant_inventory_complete'] is False
        budget = 30 if label == 'native-contract-producer' else 120
        assert own['qualification_seconds'] == budget
        assert own['implementation_sha256'] == owner_pin['sha256']
        receipt_raw = retain('ORIGINAL/preparation/' + label + '.owner.json', PREPARATION / (label + '.owner.json'))
        request_raw = retain('ORIGINAL/preparation/' + label + '.owner.json.request.json', PREPARATION / (label + '.owner.json.request.json'))
        assert hashlib.sha256(receipt_raw).hexdigest() == own['receipt_sha256']
        assert hashlib.sha256(request_raw).hexdigest() == own['request_sha256']
        receipt, request = json.loads(receipt_raw), json.loads(request_raw)
        assert all(own[key] == value for key, value in receipt.items())
        assert request['qualification_seconds'] == budget and request['cleanup_seconds'] == 3
        assert request['deadline_ns'] - request['started_ns'] == budget * 1_000_000_000
        assert request['cwd'] == str(SOURCE) and request['implementation_sha256'] == owner_pin['sha256']
        environment_keys.update(request['env'])
        for stream in ('stdout', 'stderr'):
            assert request[stream + '_path'] == str(PREPARATION / (label + '.' + stream))
            retain('ORIGINAL/preparation/' + label + '.' + stream, PREPARATION / (label + '.' + stream), call[stream])
            retain('ORIGINAL/preparation/' + label + '.owner.json.' + stream + '.log', PREPARATION / (label + '.owner.json.' + stream + '.log'))
        assert request['receipt_path'] == str(PREPARATION / (label + '.owner.json'))
        if label == 'native-contract-producer':
            raw = retain('ORIGINAL/preparation/' + label + '.input', PREPARATION / (label + '.input'), call['input'])
            assert request['command'][1:5] == ['-I', '-S', '-B', '-c'] and len(request['command']) == 6
            code = request['command'][5]
            code_tree = ast.parse(code)
            assignment = next(node for node in code_tree.body if isinstance(node, ast.Assign)
                              and isinstance(node.targets[0], ast.Tuple))
            capture_value = ast.literal_eval(assignment.value)
            expected_capture = (str(PREPARATION / (label + '.input')), len(raw), hashlib.sha256(raw).hexdigest(), call['argv'], request['env'])
            assert capture_value == expected_capture
            assert code == stdin_template.replace('CAPTURE', repr(expected_capture), 1)
            assert raw == read(PREPARATION / 'contract-producer-input.hiascg')[0]
            assert members['ORIGINAL/preparation/' + label + '.stdout'] == members['GENERATED/docs/HIA_SELFHOST_CORE_SUPPORT.json']
        else:
            assert request['command'] == call['argv']
        call_records.append({'label': label, 'argv': call['argv'], 'returncode': 0,
                             'qualification_seconds': budget, 'cleanup_seconds': 3,
                             'request_sha256': own['request_sha256'], 'receipt_sha256': own['receipt_sha256'],
                             'stdout': call['stdout'], 'stderr': call['stderr'], 'kernel_echild': True})
    for path in sorted(PREPARATION.rglob('*')):
        assert not path.is_symlink(), path
        if path.is_file():
            name = 'ORIGINAL/preparation/' + path.relative_to(PREPARATION).as_posix()
            if name not in members:
                retain(name, path)
    current_captures = {}
    for path, expected in outer['captured_inputs_before'].items():
        raw, actual = read(path, expected=expected['pin'])
        assert outer['captured_inputs_after'][path]['pin'] == expected['pin']
        if expected['physical_identity_required']:
            assert actual['physical_stamp'] == expected['stamp'], path
        current_captures[path] = actual
    members['READBACK/CAPTURED_INPUTS.json'] = encoded(current_captures)
    members['READBACK/SOURCE_AFTER.json.gz'] = gzip.compress(encoded(after), mtime=0)
    members['SOURCE/docs/HIA_NATIVE_SOURCE_AUTHORITY.json'] = authority_raw
    producer = inner['native_producer']
    retain('INPUT/hia-source-contract', Path(producer['path']), producer)
    contract = json.loads(members['GENERATED/docs/HIA_SELFHOST_CORE_SUPPORT.json'])
    metadata = json.loads(members['GENERATED/docs/HIA_NATIVE_SELFHOST_METADATA.json'])
    catalogue = json.loads(members['GENERATED/docs/HIA_COLD_PLAN_CATALOG.json'])
    report['contract_structure'] = {key: {'type': type(value).__name__, 'count': len(value) if isinstance(value, (dict, list)) else None}
                                    for key, value in contract.items()}
    report['metadata_structure'] = {key: type(value).__name__ for key, value in metadata.items()}
    assert type(catalogue) is list and len(catalogue) == inner['phase_count'] == 60
    report['catalogue_structure'] = {'type': 'list', 'entries': len(catalogue)}
    retain('PRIOR_CUSTODY_ATTEMPT/RESULT.json', BASE / 'current-ndu-profile-3662-output-custody-v1/RESULT.json', (13595, '29689679b5930eb1cf5a5ff30b6c42c28b18a0bcb8d5c70758d7c1ec48057456'))
    retain('PRIOR_CUSTODY_ATTEMPT/DRIVER.py', BASE / 'current-ndu-profile-3662-output-custody-driver-v1.py', (24534, '296f78e05e08aa0fc9fc4fb70337ab943551dcdb832305acca4cd1b6d55ee9b9'))
    report['prior_readonly_custody_attempt'] = {'job_id': '1a275f2de88-10ced-1ab6c', 'status': 'FAIL', 'exit_code': 1, 'reason': 'catalogue projection assumed dict; original catalogue is a list', 'product_or_author_executed': False}
    repository = OUT / 'prepared.git'
    repository.mkdir(mode=0o700)
    git(repository, 'init', '-q', '--bare')
    source_common = Path(git(SOURCE, 'rev-parse', '--git-common-dir').decode().strip())
    if not source_common.is_absolute():
        source_common = SOURCE / source_common
    source_objects = (source_common.resolve(strict=True) / 'objects').resolve(strict=True)
    (repository / 'objects/info/alternates').write_text(str(source_objects) + '\n')
    index = OUT / 'prepared.index'
    git(repository, 'read-tree', TREE, index=index)
    for row in actual_changes:
        wanted = row['after']
        raw = members['GENERATED/' + row['path']]
        written = git(repository, 'hash-object', '-w', '--stdin', data=raw).decode().strip()
        assert written == wanted['git_blob']
        git(repository, 'update-index', '--add', '--cacheinfo', wanted['mode'], written, row['path'], index=index)
    prepared_tree = git(repository, 'write-tree', index=index).decode().strip()
    tree_rows = []
    for item in git(repository, 'ls-tree', '-r', '-z', '--full-tree', prepared_tree).split(b'\0'):
        if item:
            head, name = item.split(b'\t', 1)
            mode, kind, object_id = head.decode().split()
            assert kind == 'blob'
            tree_rows.append({'path': name.decode(), 'mode': mode, 'git_blob': object_id})
    tree_rows.sort(key=lambda value: value['path'])
    assert tree_rows == [{key: row[key] for key in ('path', 'mode', 'git_blob')} for row in after]
    patch = git(repository, 'diff-tree', '--no-commit-id', '--no-ext-diff', '--no-textconv', '--binary', '-p', TREE, prepared_tree)
    members['READBACK/generated-source.patch'] = patch
    report.update(prepared_tree=prepared_tree, prepared_object_store=str(repository),
        source_files=11227, source_bytes=703562568, changed_source_count=23,
        native_changes=native, development_changes=development, changed_sources=actual_changes,
        original_call_count=11, original_calls=call_records,
        source_writers=writer_records, original_request_environment_keys=sorted(environment_keys),
        native_contract=inner['native_contract'], actual_native_producer=producer,
        output_attribution={'reference-core.json': 'source_outputs -> plan.describe -> generate writes every output',
            'cold_report_admit.hepta': 'original two-role loop writes the same gate text; full bytes equal checked source_release_cold_admit.hepta',
            'original_outer_allowlist_complete': False, 'original_inner_development_inventory_complete': False})
    capture(after)
    report['state_after_readback'] = state()
    assert report['state_after_readback'] == report['state_before_readback']
    for name, original in custody.items():
        _, current = read(original['original_path'], keep=False)
        assert current == {key: original[key] for key in current}, name
    report['all_original_inputs_and_outputs_unchanged_during_readback'] = True
    report['status'] = 'PASS'
except BaseException:
    report['status'] = 'FAIL'
    report['error'] = traceback.format_exc()
    traceback.print_exc()
finally:
    report['wall_seconds'] = time.monotonic() - started
    (OUT / 'RESULT.json').write_bytes(encoded(report))

if report['status'] != 'PASS':
    print(json.dumps({'status': report['status'], 'path': str(OUT / 'RESULT.json')}), flush=True)
    raise SystemExit(1)
members['READBACK/RESULT.json'] = encoded(report)
members['READBACK/ORIGINAL_PHYSICAL_CUSTODY.json'] = encoded(custody)
members['README.md'] = b'''# Completed normal preparation: original outputs and independent custody\n\nThe original durable job 1a275de5f98-10ced-1aa95 remains FAILED (exit 1).\nIts original inner preparation completed all 11 calls with exit 0.\nThe outer observer omitted two normal development outputs from its allowlist.\nThis separate read-only custody record retains all 23 actual changed files,\nfull original before/after maps, all original per-call records and streams.\nIt performs no product execution, authoring, preparation replay, or cold build.\nThe original inner development inventory also omitted those two files; its\noriginal report is preserved byte-for-byte. The new Git tree is the complete\nactual post-preparation source, not a relabelled success for the old observer.\nWhole cold and delivery qualification remain false.\n'''
manifest = {'schema': 'hepta.audit.native-preparation-custody-archive.v1',
            'original_outer_status': 'FAIL', 'original_inner_status': 'PASS',
            'custody_status': 'PASS', 'source_head': HEAD, 'prepared_tree': report['prepared_tree'],
            'members': [{'path': name, 'git_blob': blob(raw), **pin(raw)} for name, raw in sorted(members.items())]}
members['MANIFEST.json'] = encoded(manifest)
archive = OUT / 'native-preparation-originals.zip'
with zipfile.ZipFile(archive, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as container:
    for name, raw in sorted(members.items()):
        entry = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
        entry.compress_type = zipfile.ZIP_DEFLATED
        entry.external_attr = 0o100644 << 16
        container.writestr(entry, raw, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
raw, archive_info = read(archive)
with zipfile.ZipFile(archive) as container:
    assert container.namelist() == sorted(members)
    assert container.testzip() is None
    assert all(container.read(name) == expected for name, expected in members.items())
capsule = {'schema': 'hepta.audit.native-preparation-custody-capsule.v1',
           'archive': {'path': str(archive), **archive_info},
           'members': len(members), 'uncompressed_bytes': sum(map(len, members.values())),
           'manifest': {'git_blob': blob(members['MANIFEST.json']), **pin(members['MANIFEST.json'])},
           'original_outer_status': 'FAIL', 'original_inner_status': 'PASS',
           'custody_status': 'PASS', 'prepared_tree': report['prepared_tree'],
           'source_files': 11227, 'source_bytes': 703562568,
           'result': {'path': str(OUT / 'RESULT.json'), 'git_blob': blob(encoded(report)), **pin(encoded(report))}}
(OUT / 'CAPSULE.json').write_bytes(encoded(capsule))
print(json.dumps(capsule, sort_keys=True), flush=True)
