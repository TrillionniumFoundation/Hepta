"""Read complete public proof records as inert data; execute no project modules."""
from pathlib import Path
import base64
import hashlib
import io
import json
import re
import tarfile
import time

ROOT = Path('/workspace/scratch/38b49c2e4241/platform-emitter-semantics-001')
OFFSET = ROOT.parent / 'platform-private-offset-001'
COMMIT = '574999215deed3d82f443867ae2c92f00e2c7346'
TREE = '519d04c1fb5a3446b7310031f0e642283a6b86b6'
PARENT = '5bd4118cde88a289b2bd5ccc43b1f337677c0b51'
SELECTED = {'HiaEmitterPrimitivesSource': 'source001',
            'HiaEmitterPrimitives': 'primitives004', 'HiaEmitterReads': 'reads001',
            'HiaEmitterLoop': 'loop002', 'HiaEmitterState': 'state001',
            'HiaEmitterSymbols': 'symbols002'}
PIN_KEYS = ('bytes', 'sha256', 'git_blob')


def pins(data):
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()}


def check_pin(data, row):
    assert pins(data) == {key: row[key] for key in PIN_KEYS}, row.get('path')


def tree_hash(rows):
    by_directory = {'': []}
    seen = set()
    for row in rows:
        assert row['path'] not in seen, row['path']
        seen.add(row['path'])
        parent, _, name = row['path'].rpartition('/')
        by_directory.setdefault(parent, []).append((name, row['mode'], row['type'], row['sha']))
    checked = {}

    def visit(path):
        packed = b''
        for name, mode, kind, sha in sorted(by_directory[path],
                key=lambda row: row[0].encode() + (b'/' if row[2] == 'tree' else b'')):
            if kind == 'tree':
                assert visit((path + '/' if path else '') + name) == sha
                mode = '40000'
            else:
                assert kind == 'blob' and mode in {'100644', '100755', '120000'}
            packed += mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(sha)
        result = hashlib.sha1(b'tree ' + str(len(packed)).encode() + b'\0' + packed).hexdigest()
        checked[path] = result
        return result

    root = visit('')
    assert set(checked) == set(by_directory)
    return root, len(checked)


def leaves(rows):
    return sorted((row['path'], row['mode'], row['type'], row['sha'], row.get('size'))
                  for row in rows if row['type'] != 'tree')


def main():
    started = time.monotonic_ns()
    plan = json.loads((ROOT / 'PUBLICATION_PLAN.json').read_bytes())
    assert (plan['parent'], plan['expected_tree'], plan['expected_files'], plan['expected_bytes']) == (
        PARENT, TREE, 2557, 369779457)
    meta = {row['kind']: json.loads(row['raw'])
            for row in json.loads((ROOT / 'PUBLIC_METADATA_RAW.json').read_bytes())}
    assert meta['commit']['sha'] == COMMIT and meta['commit']['tree']['sha'] == TREE
    assert [row['sha'] for row in meta['commit']['parents']] == [PARENT]
    assert meta['ref']['object']['sha'] == COMMIT
    assert meta['ref']['ref'] == 'refs/heads/' + plan['branch']
    assert meta['tree']['truncated'] is False
    root_hash, tree_count = tree_hash(meta['tree']['tree'])
    assert root_hash == TREE
    expected = json.loads((ROOT / 'EXPECTED_PUBLIC_TREE.json').read_bytes())
    assert expected['root'] == TREE
    actual_leaves = leaves(meta['tree']['tree'])
    assert actual_leaves == leaves(expected['tree'])
    old_public = {row['name']: row['structured'] for row in
                  json.loads((OFFSET / 'PUBLIC_COMPLETE_READBACK.json').read_bytes())}
    old_tree = json.loads(old_public['tree']['content'])
    old_leaves = leaves(old_tree['tree'])
    assert len(old_leaves) == 2428 and len(actual_leaves) == 2557
    assert set(old_leaves) <= set(actual_leaves)
    assert len(actual_leaves) == plan['expected_files']
    assert sum(row[4] for row in actual_leaves) == plan['expected_bytes']
    public_rows = []
    for path in sorted(ROOT.glob('PUBLIC_BODIES_*.json')):
        public_rows.extend(json.loads(path.read_bytes()))
    assert len(public_rows) == 87
    by_blob = {}
    for row in public_rows:
        response = row['structured']
        assert response['encoding'] == 'utf-8' and not response.get('git_lfs_pointer', False)
        body = response['content'].encode('utf-8')
        assert pins(body)['git_blob'] == response['sha']
        assert response['sha'] not in by_blob
        by_blob[response['sha']] = body
    assert set(by_blob) == {row['git_blob'] for row in plan['files']}
    public = {}
    file_records = []
    for row in plan['files']:
        body = by_blob[row['git_blob']]
        check_pin(body, row)
        assert body == (ROOT / row['path']).read_bytes()
        assert (row['public_path'], '100644', 'blob', row['git_blob'], row['bytes']) in actual_leaves
        assert row['path'] not in public
        public[row['path']] = body
        file_records.append({'path': row['path'], **pins(body)})
    assert len(public) == 129
    parts = json.loads(public['checkpoint002/PARTS.json'])
    assert len(parts['parts']) == 8
    decoded = []
    for row in parts['parts']:
        body = public['checkpoint002/' + row['path']]
        check_pin(body, row)
        decoded.append(base64.b64decode(body, validate=True))
    archive = b''.join(decoded)
    check_pin(archive, parts['archive'])
    assert archive == (ROOT / 'checkpoint002/ORIGINALS.tar.gz').read_bytes()
    manifest_body = public['checkpoint002/MANIFEST.json']
    check_pin(manifest_body, parts['manifest'])
    manifest = json.loads(manifest_body)
    assert (manifest['paths'], manifest['expanded_bytes'], manifest['unique_contents'],
            manifest['unique_bytes']) == (477, 271474534, 140, 25000012)
    files = manifest['files']
    assert len(files) == len({row['path'] for row in files}) == 477
    assert sum(row['bytes'] for row in files) == manifest['expanded_bytes']
    objects = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode='r:gz') as tar:
        members = tar.getmembers()
        expected_names = {'MANIFEST.json'} | {'objects/' + row['git_blob'] for row in files}
        assert len(members) == len(expected_names) == 141
        assert {member.name for member in members} == expected_names
        for member in members:
            assert member.isfile() and member.mode == 0o600 and member.mtime == 0
            body = tar.extractfile(member).read()
            assert len(body) == member.size
            if member.name == 'MANIFEST.json':
                assert body == manifest_body
            else:
                sha = member.name.removeprefix('objects/')
                assert pins(body)['git_blob'] == sha
                objects[sha] = body
    assert len(objects) == 140 and sum(map(len, objects.values())) == 25000012
    originals = {}
    for row in files:
        body = objects[row['git_blob']]
        check_pin(body, row)
        assert row['mode'] == row['physical'][2] & 0o777
        assert row['physical'][6] == row['bytes']
        originals[row['path']] = body
        if row['path'] in public:
            assert body == public[row['path']]
    readback = json.loads(public['checkpoint002/READBACK.json'])
    assert readback['passed'] and readback['all_current_physical_before'] == readback['all_current_physical_after']
    assert readback['all_current_physical_before'] == {row['path']: row['physical'] for row in files}
    assert readback['working_copies_complete_after_readback_only'] is True
    assert readback['working_copy_identity_before_call_observed_independently'] is False
    assert readback['new_hia_or_native_or_target_calls'] == 0 and readback['old_math_attempts_repeated'] is False
    assert readback['source_parser_formally_proved'] is False
    assert readback['unconditional_compiler_refinement_proved'] is False
    assert readback['normal_or_cold_or_installed_qualification_granted'] is False
    checker = json.loads(originals['CHECKER_BEFORE.json'])
    assert checker == json.loads(originals['CHECKER_AFTER.json']) and len(checker) == 809
    assert sum(row['bytes'] for row in checker.values()) == 1112172193
    attempt_names = sorted(path.split('/')[1] for path in originals
                           if path.startswith('attempts/') and path.endswith('/RESULT.json'))
    assert len(attempt_names) == 11
    dependency_records, attempt_records = [], []
    for attempt in attempt_names:
        prefix = 'attempts/' + attempt + '/'
        record = json.loads(originals[prefix + 'RESULT.json'])
        raw_owner = originals[prefix + 'OWNER.json']
        owner = json.loads(raw_owner)
        decorated = record['owner']
        assert set(decorated) == set(owner) | {'receipt_sha256', 'supervisor_returncode'}
        assert {key: decorated[key] for key in owner} == owner
        assert decorated['receipt_sha256'] == hashlib.sha256(raw_owner).hexdigest()
        assert decorated['supervisor_returncode'] == owner['returncode']
        assert record['budget_seconds'] == owner['qualification_seconds'] == 60
        assert record['cleanup_seconds'] == owner['cleanup_seconds'] == 3
        assert owner['cleanup']['complete'] and owner['cleanup']['observed_echild']
        assert not owner['timed_out'] and not record['hia_or_native_target_executed']
        for key in ('source', 'checked_imports', 'owner_source'):
            assert record[key + '_before'] == record[key + '_after']
        assert record['source_unchanged'] and record['checked_imports_unchanged']
        assert record['checker_before_after_equal']
        for moment in ('BEFORE', 'AFTER'):
            assert json.loads(originals[prefix + 'CHECKER_' + moment + '.json']) == checker
        expected_work = set(record['source_before']) | set(record['checked_imports_before'])
        for key in ('source_before', 'checked_imports_before'):
            for name, identity in record[key].items():
                check_pin(originals[prefix + 'work/' + name], identity)
        if 'output_module' in record:
            name = record['module'] + '.olean'
            expected_work.add(name)
            check_pin(originals[prefix + 'work/' + name], record['output_module'])
        assert {path.removeprefix(prefix + 'work/') for path in originals
                if path.startswith(prefix + 'work/')} == expected_work
        selected = SELECTED.get(record['module']) == attempt
        dependencies = []
        if selected:
            assert record['passed'] and owner['returncode'] == 0
            assert not record['excluded_axioms_present'] and not originals[prefix + 'stderr.txt']
            source = originals[prefix + 'work/' + record['module'] + '.lean']
            assert source == originals['source/formal/' + record['module'] + '.lean']
            stdout = originals[prefix + 'stdout.txt'].decode()
            pattern = re.compile(r"'([^']+)' (?:depends on axioms: \[([^]]*)\]|does not depend on any axioms)\n?")
            cursor = 0
            for match in pattern.finditer(stdout):
                assert not stdout[cursor:match.start()].strip()
                axioms = [name.strip() for name in (match[2] or '').split(',') if name.strip()]
                assert set(axioms) <= {'propext', 'Classical.choice', 'Quot.sound'}
                dependencies.append({'module': record['module'], 'theorem': match[1], 'axioms': axioms})
                cursor = match.end()
            assert not stdout[cursor:].strip()
            expected_names = ['HiaEmitterPrimitives.' + name for name in
                              re.findall(r'^#print axioms (\w+)$', source.decode(), re.M)]
            assert [row['theorem'] for row in dependencies] == expected_names
            assert not re.search(r'^\s*(?:axiom\s|unsafe\s|sorry\b|admit\b)', source.decode(), re.M)
            dependency_records.extend(dependencies)
        else:
            assert not record['passed'] and owner['returncode'] != 0
        attempt_records.append({'attempt': attempt, 'module': record['module'],
                                'passed': record['passed'], 'selected': selected,
                                'returncode': owner['returncode'], 'printed_theorems': len(dependencies)})
    assert sum(row['selected'] for row in attempt_records) == 6
    assert sum(not row['passed'] for row in attempt_records) == 5
    assert dependency_records == readback['dependencies'] and len(dependency_records) == 38
    prior = json.loads(originals['prior/result-byte-manifest.json'])
    prior_attempt_paths = [row['path'] for row in prior['files']
                           if row['path'].startswith('attempts/') and row['path'].endswith('/RESULT.json')]
    assert len(prior_attempt_paths) == 35
    source = json.loads(originals['SOURCE_EXTRACTION.json'])
    paths = json.loads(originals['EMITTER_PATHS_V2.json'])
    assert source['passed'] and paths['passed'] and len(paths['source_paths']) == 8
    assert source['producer_source']['git_blob'] == paths['producer_source']['git_blob'] == '0c6bcb83bd05cb1aceb4ac8f896ca919627108c3'
    check_pin(originals['inputs/current_budgeted_core_object.hepta'], source['producer_source'])
    check_pin(originals['source/formal/HiaEmitterPrimitivesSource.lean'], source['generated_lean'])
    check_pin(originals['check_emitter_paths.py'], paths['reader_source'])
    result = {'schema': 'hepta.audit.emitter-source-public-custody.v1', 'passed': True,
              'commit': COMMIT, 'parent': PARENT, 'tree': TREE, 'branch': plan['branch'],
              'all_tree_leaves': len(actual_leaves), 'all_tree_bytes': sum(row[4] for row in actual_leaves),
              'all_merkle_trees': tree_count, 'unchanged_prior_leaves': len(old_leaves),
              'new_public_paths': len(public), 'complete_unique_public_bodies': len(by_blob),
              'complete_public_file_readbacks': file_records, 'archive': pins(archive),
              'archive_members': 141, 'original_paths': 477, 'original_logical_bytes': 271474534,
              'original_unique_contents': 140, 'original_unique_bytes': 25000012,
              'new_attempts': attempt_records, 'new_attempts_count': 11, 'new_failed_attempts': 5,
              'selected_modules': 6, 'printed_theorem_records': 38,
              'prior_attempt_paths_retained': len(prior_attempt_paths),
              'old_mathematical_calls_repeated': False, 'new_project_or_lean_or_native_calls': 0,
              'unconditional_compiler_refinement_proved': False,
              'normal_or_cold_or_installed_qualification_granted': False,
              'working_copy_identity_before_call_observed_independently': False,
              'elapsed_ns': time.monotonic_ns() - started}
    (Path('/tmp/hia-root-recovery-38b4-001') / 'PROOF38_ROOT_COMPLETE_READBACK.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(json.dumps({key: value for key, value in result.items()
                      if key not in {'complete_public_file_readbacks', 'new_attempts'}}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
