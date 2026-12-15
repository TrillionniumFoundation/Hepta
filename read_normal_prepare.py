"""Read one immutable successful normal-prepare artifact and export its exact bytes.

Data-only reader: no product imports, compilation, child execution or replay.
The old source gates, preseed and eleven prepare calls remain original evidence.
"""
from pathlib import Path
import argparse, base64, binascii, gzip, hashlib, io, json, os, re, stat, sys, time
import traceback, urllib.parse, urllib.request, zipfile

HEAD = '85fe0d59c54c3813f9c774af07c046c852bded25'
BEFORE_TREE = '1be3818cc5a1105033d83e3da533ca8e15b358b3'
AFTER_TREE = '392dbe9ee1b357c86ab53918a0ac0be53726de63'
ORIGINAL_RUN = 49443557641
ORIGINAL_JOB = 152198805283
ARTIFACT_ID = 16833683126
ARTIFACT = {'bytes': 7401899, 'sha256': '3b0c4cc6254031e30f114a145e9bc5260ac4548cdca8d01a0333640569e71111'}
BRANCH = 'audit/hia-85fe-normal-prepare-readback-38b4-v2'
DATA_TOKEN = None
GENERATED_FILES = (
    "docs/HIA_COLD_PLAN_CATALOG.json",
    "docs/HIA_NATIVE_SELFHOST_METADATA.json",
    "docs/HIA_SELFHOST_CORE_SUPPORT.json",
    "examples/hia_bootstrap/cold_plans/modified-exports.hiacases",
    "examples/hia_bootstrap/cold_plans/modified-exports.json",
    "examples/hia_bootstrap/cold_plans/original-exports.hiacases",
    "examples/hia_bootstrap/cold_plans/original-exports.json",
    "examples/hia_bootstrap/cold_plans/reference-exports.hiacases",
    "examples/hia_bootstrap/cold_plans/reference-exports.json",
    "examples/hia_bootstrap/cold_report_admit.hepta",
    "examples/hia_bootstrap/source_release_cold_admit.hepta",
)
SELECTED_FILES = (
    "RESULT.json",
    "RUNNER_AFTER.json",
    "RUNNER_BEFORE.json",
    "SOURCE_AFTER.json.gz",
    "SOURCE_BEFORE.json.gz",
    "generated/docs/HIA_COLD_PLAN_CATALOG.json",
    "generated/docs/HIA_NATIVE_SELFHOST_METADATA.json",
    "generated/docs/HIA_SELFHOST_CORE_SUPPORT.json",
    "generated/examples/hia_bootstrap/cold_plans/modified-exports.hiacases",
    "generated/examples/hia_bootstrap/cold_plans/modified-exports.json",
    "generated/examples/hia_bootstrap/cold_plans/original-exports.hiacases",
    "generated/examples/hia_bootstrap/cold_plans/original-exports.json",
    "generated/examples/hia_bootstrap/cold_plans/reference-exports.hiacases",
    "generated/examples/hia_bootstrap/cold_plans/reference-exports.json",
    "generated/examples/hia_bootstrap/cold_report_admit.hepta",
    "generated/examples/hia_bootstrap/source_release_cold_admit.hepta",
    "inputs/current-source-controls/ARTIFACT_READBACK.json",
    "inputs/current-source-controls/RESULT.json",
    "inputs/current-source-controls/stderr.bin",
    "preparation/after-source-pins.json",
    "preparation/report.json",
    "preparation/source-manifest.hiasxm",
    "preparation/source-manifest.json",
    "stderr",
    "stdout",
)
TRANSPORT_PATHS = (
    "MEMBERS.json",
    "archive/original-normal-prepare.zip",
    "READBACK.json",
    "originals/RESULT.json",
    "originals/RUNNER_AFTER.json",
    "originals/RUNNER_BEFORE.json",
    "originals/SOURCE_AFTER.json.gz",
    "originals/SOURCE_BEFORE.json.gz",
    "originals/generated/docs/HIA_COLD_PLAN_CATALOG.json",
    "originals/generated/docs/HIA_NATIVE_SELFHOST_METADATA.json",
    "originals/generated/docs/HIA_SELFHOST_CORE_SUPPORT.json",
    "originals/generated/examples/hia_bootstrap/cold_plans/modified-exports.hiacases",
    "originals/generated/examples/hia_bootstrap/cold_plans/modified-exports.json",
    "originals/generated/examples/hia_bootstrap/cold_plans/original-exports.hiacases",
    "originals/generated/examples/hia_bootstrap/cold_plans/original-exports.json",
    "originals/generated/examples/hia_bootstrap/cold_plans/reference-exports.hiacases",
    "originals/generated/examples/hia_bootstrap/cold_plans/reference-exports.json",
    "originals/generated/examples/hia_bootstrap/cold_report_admit.hepta",
    "originals/generated/examples/hia_bootstrap/source_release_cold_admit.hepta",
    "originals/inputs/current-source-controls/ARTIFACT_READBACK.json",
    "originals/inputs/current-source-controls/RESULT.json",
    "originals/inputs/current-source-controls/stderr.bin",
    "originals/preparation/after-source-pins.json",
    "originals/preparation/report.json",
    "originals/preparation/source-manifest.hiasxm",
    "originals/preparation/source-manifest.json",
    "originals/stderr",
    "originals/stdout",
)
CALLS = (
    'release-source-dependencies', 'release-stage-recipes', 'worker-native-authority',
    'source-qualification-phases', 'native-contract-producer', 'worker-native-authority-check',
    'source_release_cold_admit-check', 'cold_report_admit-check',
    'release-stage-recipes-check', 'source-qualification-phases-check', 'release-contract-check')
PARSER = argparse.ArgumentParser(description=__doc__)
PARSER.add_argument('--evidence', required=True, type=Path)
OUT = PARSER.parse_args().evidence.absolute()
assert not OUT.exists() and not any(path.is_symlink() for path in OUT.parents)
OUT.mkdir(mode=0o700, parents=True)
started = time.monotonic()
report = {'schema': 'hepta.audit.normal-native-85fe-original-artifact-readback.v2',
    'status': 'RUNNING', 'workflow_run': ORIGINAL_RUN, 'workflow_job': ORIGINAL_JOB,
    'artifact_id': ARTIFACT_ID, 'artifact': ARTIFACT, 'source_head': HEAD,
    'prior_data_reader': {'run': 49445166660, 'job': 152204335114, 'conclusion': 'cancelled'},
    'transport_scope': 'fixed original bytes to Git blobs; no commits or refs',
    'source_before_tree': BEFORE_TREE, 'source_after_tree': AFTER_TREE,
    'reader_native_executed': False, 'product_source_bytes_reread': False,
    'source_gate_reexecuted': False, 'preseed_reexecuted': False,
    'normal_prepare_reexecuted': False, 'construct_qualified': False,
    'whole_cold_qualified': False, 'whole_native_delivery_qualified': False}

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def git_object(raw, kind='blob'):
    return hashlib.sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()

def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()

def json_read(raw):
    def pairs(values):
        result = {}
        for key, value in values:
            assert key not in result, ('duplicate JSON key', key)
            result[key] = value
        return result
    def bad_constant(value):
        raise ValueError(value)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=bad_constant)

def safe_name(name):
    assert isinstance(name, str) and name and '\0' not in name and '\\' not in name
    path = Path(name)
    assert not path.is_absolute() and all(part not in ('', '.', '..') for part in name.split('/'))
    return path

def archive_read(raw, limit=64 * 1024 * 1024):
    values, manifest = {}, {}
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        infos = archive.infolist()
        assert 1 <= len(infos) <= 512
        assert len({item.filename for item in infos}) == len(infos)
        assert sum(item.file_size for item in infos) <= limit
        for item in infos:
            safe_name(item.filename)
            assert not item.is_dir() and not (item.flag_bits & 1)
            assert stat.S_IFMT(item.external_attr >> 16) in (0, stat.S_IFREG)
            assert item.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
            assert 0 <= item.file_size <= 16 * 1024 * 1024
            data = archive.read(item)
            assert len(data) == item.file_size and (binascii.crc32(data) & 0xffffffff) == item.CRC
            values[item.filename] = data
            manifest[item.filename] = {**pin(data), 'git_blob': git_object(data), 'crc32': item.CRC}
    return values, manifest

def source_rows(data, expected):
    with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:
        raw = stream.read(expected['bytes'] + 1)
        assert stream.read(1) == b''
    assert pin(raw) == {key: expected[key] for key in ('bytes', 'sha256')}
    rows = json_read(raw)
    assert isinstance(rows, list) and len(rows) == 11227
    assert [row['path'] for row in rows] == sorted({row['path'] for row in rows})
    for row in rows:
        safe_name(row['path'])
        assert set(row) == {'path', 'mode', 'bytes', 'git_blob', 'sha256'}
        assert row['mode'] in ('100644', '100755')
        assert type(row['bytes']) is int and row['bytes'] >= 0
        assert re.fullmatch('[0-9a-f]{40}', row['git_blob'])
        assert re.fullmatch('[0-9a-f]{64}', row['sha256'])
    assert sum(row['bytes'] for row in rows) == expected['source_bytes']
    return rows

def tree_hash(rows):
    directories = {'': {}}
    for row in rows:
        parts = row['path'].split('/')
        parent = ''
        for index, name in enumerate(parts[:-1]):
            directory = '/'.join(parts[:index + 1])
            if directory not in directories:
                assert name not in directories[parent]
                directories[directory] = {}
                directories[parent][name] = ('tree', directory)
            else:
                assert directories[parent].get(name) == ('tree', directory)
            parent = directory
        name = parts[-1]
        assert name not in directories[parent]
        directories[parent][name] = ('blob', row)
    def visit(directory):
        values = directories[directory]
        payload = bytearray()
        for name in sorted(values, key=lambda name: (name + ('/' if values[name][0] == 'tree' else '')).encode()):
            kind, value = values[name]
            mode, identity = ('40000', visit(value)) if kind == 'tree' else (value['mode'], value['git_blob'])
            payload.extend((mode + ' ' + name).encode() + b'\0' + bytes.fromhex(identity))
        return git_object(bytes(payload), 'tree')
    return visit('')

def require(condition, message):
    if not condition:
        raise ValueError(message)

blob = git_object
document = json_read

def publish_blob(raw):
    """Fixed raw-data transport. Never create commits, refs, subprocesses or native execution."""
    require(isinstance(DATA_TOKEN, str) and bool(DATA_TOKEN), "fixed-data token unavailable")
    require(0 <= len(raw) <= 32 << 20, "fixed-data blob exceeds transport bound")
    expected = blob(raw)
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, request, fp, code, msg, headers, newurl):
            raise ValueError("Git blob API redirect refused")
    opener = urllib.request.build_opener(NoRedirect())
    headers = {"User-Agent": "Hepta-fixed-data-transport", "Accept": "application/vnd.github+json",
               "X-GitHub-Api-Version": "2022-11-28", "Authorization": "Bearer " + DATA_TOKEN}
    request = urllib.request.Request(
        "https://api.github.com/repos/TrillionniumFoundation/Hepta/git/blobs",
        data=json.dumps({"content": base64.b64encode(raw).decode("ascii"), "encoding": "base64"}).encode(),
        headers={**headers, "Content-Type": "application/json"}, method="POST")
    try:
        with opener.open(request, timeout=60) as response:
            response_raw = response.read(65537)
        require(len(response_raw) <= 65536 and document(response_raw)["sha"] == expected,
                "Git blob response identity differs")
        read_request = urllib.request.Request(
            "https://api.github.com/repos/TrillionniumFoundation/Hepta/git/blobs/" + expected,
            headers=headers)
        with opener.open(read_request, timeout=60) as response:
            read_raw = response.read((len(raw) * 2) + (1 << 20) + 1)
        require(len(read_raw) <= (len(raw) * 2) + (1 << 20), "Git blob readback exceeds bound")
        value = document(read_raw)
        require(value["sha"] == expected and value["size"] == len(raw) and value["encoding"] == "base64",
                "Git blob readback metadata differs")
        encoded = "".join(value["content"].split())
        actual = base64.b64decode(encoded, validate=True)
        require(base64.b64encode(actual).decode("ascii") == encoded and actual == raw,
                "Git blob full raw data readback differs")
    except Exception:
        raise ValueError("fixed Git blob transport or complete readback failed") from None
    finally:
        request.remove_header("Authorization")
        headers.clear()
    return {**pin(raw), "git_blob": expected, "complete_git_readback": True}

def publish(path, raw, *, transport=True):
    require(path in TRANSPORT_PATHS, "fixed transport output is not allowlisted")
    relative = safe_name(path)
    target = OUT / relative
    target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with target.open('xb') as stream:
        stream.write(raw)
    os.chmod(target, 0o444)
    item = {'path': path, **pin(raw), 'git_blob': git_object(raw)}
    assert pin(target.read_bytes()) == pin(raw)
    if transport:
        actual = publish_blob(raw)
        assert actual == {**pin(raw), 'git_blob': item['git_blob'], 'complete_git_readback': True}
        item['complete_git_readback'] = True
        print('HIA_GIT_DATA ' + json.dumps(item, sort_keys=True), flush=True)
    return item

try:
    assert os.environ.get('GITHUB_ACTIONS') == 'true'
    assert os.environ.get('GITHUB_EVENT_NAME') == 'push'
    assert os.environ.get('GITHUB_REF') == 'refs/heads/' + BRANCH
    assert os.environ.get('GITHUB_RUN_ATTEMPT') == '1'
    assert sys.version_info[:2] == (3, 12)
    DATA_TOKEN = os.environ.pop('HIA_DATA_TOKEN')
    token = DATA_TOKEN
    class Redirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, request, fp, code, message, headers, newurl):
            assert urllib.parse.urlsplit(newurl).scheme == 'https'
            selected = super().redirect_request(request, fp, code, message, headers, newurl)
            if selected is not None:
                selected.remove_header('Authorization')
            return selected
    request = urllib.request.Request(
        'https://api.github.com/repos/TrillionniumFoundation/Hepta/actions/artifacts/' + str(ARTIFACT_ID) + '/zip',
        headers={'Authorization': 'Bearer ' + token, 'User-Agent': 'Hepta-pinned-evidence-reader',
                 'Accept': 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28'})
    try:
        with urllib.request.build_opener(Redirect()).open(request, timeout=60) as response:
            raw = response.read(ARTIFACT['bytes'] + 1)
    except Exception:
        raise ValueError('fixed original preparation artifact download failed') from None
    finally:
        request.remove_header('Authorization')
        token = None
    assert pin(raw) == ARTIFACT
    files, manifest = archive_read(raw)
    original = json_read(files['RESULT.json'])
    assert original['status'] == 'PASS' and original['source_head'] == HEAD
    assert original['before_source_tree'] == BEFORE_TREE and original['prepared_tree'] == AFTER_TREE
    assert original['native_source_count'] == 1913 and original['normal_preparation_calls'] == 11
    assert original['wall_seconds'] == 63.930490284
    assert original['head_index_unchanged'] and original['authority_unchanged']
    assert original['all_changes_within_original_native_prepare_outputs']
    assert original['postflight_errors'] == []
    assert original['runner_unchanged'] and original['preseed_unchanged']
    assert not original['preseed_reexecuted'] and not original['source_control_tests_reexecuted']
    assert not original['prior_qualification_transferred']
    assert not original['whole_cold_qualified'] and not original['whole_native_delivery_qualified']
    assert original['state_before']['head'] == original['state_after']['head'] == HEAD
    assert original['state_before']['head_tree'] == original['state_after']['head_tree'] == BEFORE_TREE
    assert original['state_before']['index'] == original['state_after']['index']
    assert original['source_before']['errors'] == original['source_after']['errors'] == []
    assert original['source_before']['unknown'] == original['source_after']['unknown'] == []
    assert original['source_before']['source_bytes'] == 703601775
    assert original['source_modified'] is True
    assert original['limits'] == {'original_module_seconds': 120, 'original_contract_producer_seconds': 30,
        'outer_preparation_seconds': 600, 'term_wait_seconds': 3, 'kill_wait_seconds': 3}
    assert len(original['calls']) == 1
    call = original['calls'][0]
    assert call['returncode'] == 0 and not call['timed_out'] and call['leader_reaped']
    assert call['process_group_absent'] and call['echild']
    assert pin(files['stdout']) == call['stdout'] and pin(files['stderr']) == call['stderr']
    assert original['runner_before'] == original['runner_after']
    runner = original['runner_before']
    assert runner['head'] == '97560a68d46c33b3caa5111e10f87c5af87ce68f'
    assert runner['tree'] == '4579f5244f124c41a363fd119c778997bae17a58'
    assert set(runner['files']) == {'observe_native_prepare.py', '.github/workflows/hia-normal-prepare-85fe.yml'}
    for name, expected in runner['files'].items():
        data = files['runner/' + name]
        assert pin(data) == {key: expected[key] for key in ('bytes', 'sha256')}
        assert git_object(data) == expected['git_blob']
    assert files['DRIVER.py'] == files['runner/observe_native_prepare.py']
    assert git_object(files['DRIVER.py']) == '87d2ce66ce557d60aa56e69083698e4006d3353c'
    for side in ('BEFORE', 'AFTER'):
        assert json_read(files['RUNNER_' + side + '.json']) == runner
    before = source_rows(files['SOURCE_BEFORE.json.gz'], original['source_before'])
    after = source_rows(files['SOURCE_AFTER.json.gz'], original['source_after'])
    assert tree_hash(before) == BEFORE_TREE and tree_hash(after) == AFTER_TREE
    assert [row['path'] for row in before] == [row['path'] for row in after]
    changes = [{'path': right['path'], 'before': left, 'after': right}
               for left, right in zip(before, after) if left != right]
    assert changes == original['changed_sources']
    assert len(changes) == original['changed_source_bytes_preserved']
    generated = {name.removeprefix('generated/') for name in files if name.startswith('generated/')}
    assert generated == {row['path'] for row in changes}
    for row in changes:
        data = files['generated/' + row['path']]
        assert pin(data) == {key: row['after'][key] for key in ('bytes', 'sha256')}
        assert git_object(data) == row['after']['git_blob']
    nested_raw = files['inputs/current-source-controls-original.zip']
    assert pin(nested_raw) == {'bytes': 1802544, 'sha256': '7ad7f74e39ed97af93a9d49d868d94ccc6317dd5bcd3281d7d118f1365159682'}
    nested, nested_manifest = archive_read(nested_raw, 2 * 1024 * 1024)
    assert len(nested) == 12
    for name, data in nested.items():
        assert files['inputs/current-source-controls/' + name] == data
    control = json_read(nested['RESULT.json'])
    assert control['passed'] and control['source_head'] == HEAD and control['source_tree'] == BEFORE_TREE
    assert control['source_unchanged'] and control['runner_unchanged']
    assert control['test']['tests'] == 19 and control['test']['skipped'] == 0
    assert control['test']['returncode'] == 0 and not control['test']['timeout']
    assert control['test']['echild'] and control['test']['group_terminal']
    assert original['source_control_input']['original_run_id'] == '49440512045'
    assert original['source_control_input']['original_job_id'] == '152188448307'
    assert original['current_source_control_artifact']['members'] == nested_manifest
    authority = json_read(nested['HIA_NATIVE_SOURCE_AUTHORITY.json'])
    assert len(authority['paths']) == 1913 and authority['paths'] == sorted(set(authority['paths']))
    allowed = set(authority['paths']) | {
        'examples/hia_bootstrap/cold_build_plans/build-plan.json',
        'examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json',
        'examples/hia_bootstrap/cold_plans/reference-core.json',
        'examples/hia_bootstrap/cold_plans/reference-exports.json',
        'examples/hia_bootstrap/cold_plans/original-exports.json',
        'examples/hia_bootstrap/cold_plans/modified-exports.json',
        'examples/hia_bootstrap/cold_report_admit.hepta'}
    assert all(row['path'] in allowed for row in changes)
    inner_raw = files['preparation/report.json']
    assert pin(inner_raw) == {key: original['preparation_report'][key] for key in ('bytes', 'sha256')}
    inner = json_read(inner_raw)
    assert inner['passed'] and inner['base_commit'] == HEAD and inner['source'] == original['source']
    assert inner['source_count'] == 1913 and inner['phase_count'] == 60
    assert inner['plan_regeneration_twice_exact']
    assert inner['ndu_construction_profile'] == 'current-composition-ndu-v1'
    assert inner['source_phase_recipe_profile'] == 'current-source-length-frame-v1'
    assert not inner['target_or_successor_compiler_used']
    assert not inner['whole_cold_qualified'] and not inner['whole_native_delivery_qualified']
    assert tuple(row['label'] for row in inner['calls']) == CALLS
    assert all(row['returncode'] == 0 and row['process_ownership']['preparation_completed']
               and not row['process_ownership'].get('timed_out', False) for row in inner['calls'])
    by_path = {row['path']: row for row in after}
    assert inner['native_contract'] == {key: by_path['docs/HIA_SELFHOST_CORE_SUPPORT.json'][key]
                                        for key in ('bytes', 'sha256')}
    report.update(status='PASS', original_result=manifest['RESULT.json'],
        original_preparation_report=manifest['preparation/report.json'],
        member_count=len(files), all_members_crc_sha_git_verified=True,
        source_files=11227, source_bytes_before=703601775,
        source_bytes_after=original['source_after']['source_bytes'],
        complete_before_and_after_merkle_verified=True,
        changed_sources=changes, changed_count=len(changes), original_normal_calls=11,
        actual_original_prepare_seconds=call['wall_seconds'],
        actual_original_outer_seconds=original['wall_seconds'],
        native_contract=inner['native_contract'], native_authority_paths=1913,
        source19_result=nested_manifest['RESULT.json'],
        source19_stderr=nested_manifest['stderr.bin'])
    assert generated == set(GENERATED_FILES)
    report['member_manifest'] = publish('MEMBERS.json', canonical(manifest))
    selected = set(SELECTED_FILES)
    assert selected <= files.keys()
    transported = []
    for name in sorted(selected):
        transported.append(publish('originals/' + name, files[name]))
    report['original_archive'] = publish('archive/original-normal-prepare.zip', raw)
    report['transported_files'] = transported
    report['transported_original_members'] = len(transported)
    report['archive_is_exact_original_zip'] = True
    report['all_selected_blobs_completely_read_back'] = all(
        item['complete_git_readback'] for item in transported)
    assert time.monotonic() - started < 180
except BaseException:
    report['status'] = 'FAIL'
    report['error'] = traceback.format_exc()
    traceback.print_exc()
finally:
    report['reader_seconds'] = time.monotonic() - started
    report['reader_run'] = os.environ.get('GITHUB_RUN_ID')
    report['reader_head'] = os.environ.get('GITHUB_SHA')
    try:
        receipt = publish('READBACK.json', canonical(report))
        print('HIA_SUMMARY ' + json.dumps({**{key: report.get(key) for key in (
            'status', 'artifact_id', 'member_count', 'changed_count', 'source_bytes_after',
            'source_after_tree', 'reader_seconds', 'whole_cold_qualified')},
            'readback_git_blob': receipt['git_blob']}, sort_keys=True), flush=True)
    finally:
        DATA_TOKEN = None
raise SystemExit(0 if report['status'] == 'PASS' else 1)
