"""Read the one original source32 ZIP. No product import, subprocess or execution."""
from pathlib import Path
import ast
import gzip
import hashlib
import json
import re
import stat
import zipfile

ROOT = Path('/tmp/native1913-source32-original-49510551679-v1')
ARCHIVE = ROOT / 'source32-original-49510551679.zip'
HEAD = '866adb290d6ccabdec3313cb3f3430ad92e734a2'
TREE = 'aab19b64e1359ff0d25f32a062ed77f3deec60e2'
RUNNER = '89a6276dc94fbec028ad584979e037be607b6d51'
RUNNER_TREE = '78a5b2b0f145a97c34b0c8fb0fd4c1e99ccf020f'
SELECTORS = (
    'tests.test_hia_cold_small_records',
    'tests.test_hia_cold_lz_dictionary',
    'tests.test_hia_cold_journal_raw_bypass',
    'tests.test_hia_cold_codec_word_reductions',
    'tests.test_hia_cold_driver_frame',
    'tests.test_hia_cold_codec_loops',
    'tests.test_hia_cold_bulk_word.ColdBulkWordScopeTests.test_driver_only_put_changes_and_original_partial_trap_order_remains',
)
NAMES = {
    'RESULT.json', 'SOURCE_BEFORE.json.gz', 'SOURCE_AFTER.json.gz',
    'SOURCE_BEFORE.commit', 'SOURCE_AFTER.commit', 'RUNNER_BEFORE.json',
    'RUNNER_AFTER.json', 'HIA_NATIVE_SOURCE_AUTHORITY.json', 'stdout.bin',
    'stderr.bin', 'runner/observe_current1913.py',
    'runner/.github/workflows/hia-current1913-source.yml',
}


def git_hash(data, kind='blob'):
    return hashlib.sha1(kind.encode() + b' ' + str(len(data)).encode() + b'\0' + data).hexdigest()


def pin(data):
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}


def full_pin(data):
    return {**pin(data), 'git_blob': git_hash(data)}


def merkle(rows):
    root = {}
    for path, row in rows.items():
        bits = path.split('/')
        assert all(part not in ('', '.', '..') for part in bits), path
        node = root
        for part in bits[:-1]:
            node = node.setdefault(part, {})
            assert isinstance(node, dict), path
        assert bits[-1] not in node, path
        node[bits[-1]] = (row['git_mode'], row['git_blob'])

    def digest(node):
        entries = []
        for name, child in node.items():
            if isinstance(child, dict):
                mode, sha, key = '40000', digest(child), name.encode() + b'/'
            else:
                mode, sha = child
                key = name.encode()
            entries.append((key, mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(sha)))
        return git_hash(b''.join(row[1] for row in sorted(entries)), 'tree')

    return digest(root)


raw = ARCHIVE.read_bytes()
assert full_pin(raw) == {
    'bytes': 2058280,
    'sha256': '60c8f17396e6c4c1cd8d21135e08d9811c769aa9a975f83eb97b006d0aa78c9e',
    'git_blob': 'b69a5b859a2410d6e9da64f24cc9580709f490fc',
}
with zipfile.ZipFile(ARCHIVE) as archive:
    infos = archive.infolist()
    assert len(infos) == len(NAMES) and {x.filename for x in infos} == NAMES
    assert archive.testzip() is None
    assert all(not x.is_dir() and stat.S_ISREG(x.external_attr >> 16) for x in infos)
    members = {x.filename: archive.read(x) for x in infos}

result = json.loads(members['RESULT.json'])
assert result['schema'] == 'hepta.audit.current1913-short-arguments-actions-source-controls.v1'
assert result['passed'] is True
assert all(result[x] is True for x in ('source_only', 'source_unchanged', 'runner_unchanged'))
assert all(result[x] is False for x in (
    'native_executed', 'native_construct_qualified', 'whole_cold_qualified',
    'whole_native_delivery_qualified'))
assert result['source_head'] == HEAD and result['source_tree'] == TREE
assert result['source_count'] == 11246 and result['source_bytes'] == 704629685
assert result['expected_tests'] == 32
assert (result['test_seconds'], result['cleanup_seconds'], result['cleanup_escalation_seconds']) == (180, 3, 3)
assert tuple(result['all_test_selectors']) == SELECTORS
assert result['command'][1:] == ['-B', 'tools/run_hia_unittest_gate.py', *SELECTORS]
test = result['test']
assert test['returncode'] == 0 and test['timeout'] is False
assert test['group_terminal'] is True and test['echild'] is True and test['waitpid'] is None
assert (test['tests'], test['skipped']) == (32, 0)
for key in ('stdout', 'stderr'):
    assert pin(members[key + '.bin']) == test[key]
stderr = members['stderr.bin']
assert re.findall(rb'Ran (\d+) tests? in', stderr) == [b'32']
assert re.search(rb'\nOK\n?$', stderr)
assert len(re.findall(rb'^test_.* \.\.\. ok$', stderr, re.M)) == 32
assert not re.search(rb'(\.\.\. (?:skipped|expected failure)|FAILED \(|ERROR:|FAIL:)', stderr)

source_record = result['source_before']
assert source_record == result['source_after']
assert source_record['head'] == HEAD and source_record['tree'] == TREE
assert source_record['files'] == 11246 and source_record['source_bytes'] == 704629685
assert members['SOURCE_BEFORE.json.gz'] == members['SOURCE_AFTER.json.gz']
zipped = members['SOURCE_BEFORE.json.gz']
source_raw = gzip.decompress(zipped)
assert pin(zipped) == source_record['map_gzip']
assert pin(source_raw) == source_record['map']
rows = json.loads(source_raw)
assert len(rows) == 11246 and sum(x['bytes'] for x in rows.values()) == 704629685
assert all(set(row) == {'bytes', 'sha256', 'git_blob', 'git_mode', 'mode', 'nlink', 'physical'} for row in rows.values())
for name, row in rows.items():
    assert row['git_mode'] in ('100644', '100755') and row['nlink'] == 1, name
    expected_mode = 0o755 if row['git_mode'] == '100755' else 0o644
    assert row['mode'] == expected_mode, name
    physical = row['physical']
    assert isinstance(physical, list) and len(physical) == 9, name
    assert stat.S_ISREG(physical[2]) and stat.S_IMODE(physical[2]) == expected_mode, name
    assert physical[5] == 1 and physical[6] == row['bytes'], name
    assert re.fullmatch('[0-9a-f]{40}', row['git_blob']) and re.fullmatch('[0-9a-f]{64}', row['sha256']), name
assert merkle(rows) == TREE
commit = members['SOURCE_BEFORE.commit']
assert members['SOURCE_AFTER.commit'] == commit
assert pin(commit) == source_record['commit'] and git_hash(commit, 'commit') == HEAD
assert commit.startswith(('tree ' + TREE + '\n').encode())

runner = json.loads(members['RUNNER_BEFORE.json'])
assert members['RUNNER_AFTER.json'] == members['RUNNER_BEFORE.json']
assert runner == result['runner_before'] == result['runner_after']
assert runner['head'] == RUNNER and runner['tree'] == RUNNER_TREE
assert set(runner['files']) == {'.github/workflows/hia-current1913-source.yml', 'observe_current1913.py'}
for name, row in runner['files'].items():
    actual = members['runner/' + name]
    assert full_pin(actual) == {k: row[k] for k in ('bytes', 'sha256', 'git_blob')}
    assert row['git_mode'] == '100644'
assert merkle(runner['files']) == RUNNER_TREE
env = result['environment']
assert env['trigger_head'] == RUNNER and env['run_id'] == '49510551679' and env['run_attempt'] == '1'
assert env['provider'] == 'GitHub Actions'
assert len(env['cpu_affinity_actual']) == 1 and env['cpu_affinity_actual'] == [env['selected_cpu']]
assert env['nice_actual'] == 10
dependency = {x['name']: x['version'] for x in env['dependencies']}
assert {k: dependency[k] for k in ('jsonschema', 'setuptools', 'z3-solver')} == {
    'jsonschema': '4.26.0', 'setuptools': '78.1.1', 'z3-solver': '4.15.4.0'}
authority = members['HIA_NATIVE_SOURCE_AUTHORITY.json']
assert full_pin(authority) == {
    'bytes': 114992, 'sha256': '08f2fa3ea89c9e0cc62570c21c9a216d2a170a4f6493a380a1d26a55d7c16e2c',
    'git_blob': '5d5c3361c2202bfed4e6deb697e62c7bd17efb2d'}
assert {k: rows['docs/HIA_NATIVE_SOURCE_AUTHORITY.json'][k] for k in ('bytes', 'sha256', 'git_blob')} == full_pin(authority)
auth = json.loads(authority)
assert set(auth) == {'paths', 'schema'} and len(auth['paths']) == 1913
assert auth['paths'] == sorted(set(auth['paths']))
assert set(auth['paths']) <= set(rows)
driver_name = 'examples/hia_bootstrap/cold_qualification_driver.hepta'
assert {k: rows[driver_name][k] for k in ('bytes', 'sha256', 'git_blob')} == {
    'bytes': 376461, 'sha256': 'cf190d253431fac254f92354d4f3389edd0a93bab93b2bf7d6105c86b7f9b40c',
    'git_blob': 'c76d2d21e392ad024ddfd9fade4af4692414d048'}
own = members['runner/observe_current1913.py']
marker = b'    argv = [sys.executable, "-B", "tools/run_hia_unittest_gate.py", *INPUT["test_selectors"]]\n'
starts = [x.start() for x in re.finditer(re.escape(marker), own)]
assert len(starts) == 1
owner = own[starts[0]:starts[0] + 2144]
assert pin(owner) == result['original_test_owner'] == {
    'bytes': 2144, 'sha256': '676e0ff104eb97552f33198c9104b476e90ff521576f469bf13093f1fa57881e'}

output = {
    'schema': 'hepta.audit.source32-original-complete-readback.v1',
    'passed': True, 'run': 49510551679, 'job': 152423863871,
    'artifact': 16865251973, 'archive': full_pin(raw),
    'members': {name: full_pin(data) for name, data in sorted(members.items())},
    'source': {'head': HEAD, 'tree': TREE, 'files': len(rows), 'bytes': sum(x['bytes'] for x in rows.values()),
               'merkle_recomputed': True, 'complete_original_physical_before_after_equal': True,
               'map': pin(source_raw), 'commit': full_pin(commit)},
    'runner': {'head': RUNNER, 'tree': RUNNER_TREE, 'merkle_recomputed': True,
               'two_actual_files_unchanged': True, 'original_owner': pin(owner)},
    'test': test, 'outer_seconds': result['seconds'],
    'physical_comparison_scope': 'Original source32 run only; no new host inode identity claimed.',
    'native_executed_by_reader': False, 'tests_reexecuted': False,
    'old_normal_author_missing_original_maps_repaired': False,
    'whole_cold_or_delivery_qualification': False,
}
(ROOT / 'READBACK.json').write_text(json.dumps(output, sort_keys=True, indent=2) + '\n')
for name in ('RESULT.json', 'stderr.bin', 'stdout.bin'):
    (ROOT / ('original-' + name)).write_bytes(members[name])
print(json.dumps(output, sort_keys=True))
