"""Pure-data complete readback of the one bound normal package observation."""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import stat
import traceback
import zipfile

SOURCE = '5a624b9a50498f0cab64b102f21e18c034012fb7'
TREE = 'd907038a8da49694e9ea4b1512e23c5765739827'
RUNNER = 'ce18ec5d75ddceaeb450a13f4e004d8340f4914c'
RUN = 49732189114
JOB = 153200663718
FILES = 11353
BYTES = 722503442
PREFIX = 'normal-base-ndu-001/'
GENERATED = 'examples/hia_bootstrap/ndu_package_members.hepta'
CLASS = 'tests.test_hia_current_base_ndu_profile.CurrentBaseNduProfileSourceTests'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError('duplicate JSON key: ' + key)
        out[key] = value
    return out


def parse(raw):
    return json.loads(raw.decode('utf-8'), object_pairs_hook=unique)


def save(path, data):
    raw = (json.dumps(data, indent=2, sort_keys=True) + '\n').encode()
    path.write_bytes(raw)
    assert path.read_bytes() == raw
    return pin(raw)


def tree_hash(rows):
    children = {}
    for row in rows:
        path = PurePosixPath(row['path'])
        assert not path.is_absolute() and '..' not in path.parts and str(path) == row['path']
        parent = ''
        for part in path.parts[:-1]:
            child = part if not parent else parent + '/' + part
            prior = children.setdefault(parent, {}).setdefault(part, ('tree', child))
            assert prior == ('tree', child)
            parent = child
        assert path.name not in children.setdefault(parent, {})
        children[parent][path.name] = ('blob', row)

    def digest(directory):
        entries = []
        for name, (kind, item) in children.get(directory, {}).items():
            if kind == 'tree':
                mode, sha, key = '40000', digest(item), name.encode() + b'/'
            else:
                mode, sha, key = item['mode'], item['sha'], name.encode()
                assert mode in ('100644', '100755')
            entries.append((key, mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(sha)))
        raw = b''.join(value for _, value in sorted(entries))
        return hashlib.sha1(b'tree ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()

    return digest('')


def checked_map(raw):
    value = parse(raw)
    assert set(value) == {'files', 'errors'} and value['errors'] == {}
    files = value['files']
    assert type(files) is dict and len(files) == FILES
    expected = {'bytes', 'sha256', 'git_blob', 'mode', 'inode', 'device', 'mtime_ns', 'ctime_ns', 'nlink'}
    for path, row in files.items():
        assert set(row) == expected, path
        for name in expected - {'sha256', 'git_blob'}:
            assert type(row[name]) is int and row[name] >= 0, (path, name)
        assert row['mode'] in (0o644, 0o755) and row['nlink'] == 1, path
        assert re.fullmatch('[0-9a-f]{64}', row['sha256'])
        assert re.fullmatch('[0-9a-f]{40}', row['git_blob'])
    return files


def check_success(members):
    get = lambda name: parse(members[name])
    inventory = get('INPUT_TREE.json')
    preflight = get('PREFLIGHT.json')
    assert inventory['source_head'] == SOURCE and inventory['source_tree'] == TREE
    rows = inventory['entries']
    assert len(rows) == FILES and sum(row['size'] for row in rows) == BYTES
    assert len({row['path'] for row in rows}) == FILES
    assert all(row['type'] == 'blob' for row in rows)
    assert tree_hash(rows) == TREE
    assert preflight['source_head'] == SOURCE and preflight['source_tree'] == TREE
    assert preflight['source_files'] == FILES and preflight['source_bytes'] == BYTES
    assert preflight['status'] == 'SOURCE_INVENTORY_READY'
    assert preflight['input_tree'] == pin(members['INPUT_TREE.json'])
    assert preflight['runner']['GITHUB_RUN_ID'] == str(RUN)
    assert preflight['runner']['GITHUB_RUN_ATTEMPT'] == '1'
    assert preflight['runner']['GITHUB_SHA'] == RUNNER
    assert preflight['product_executed'] is False and preflight['native_constructor_replayed'] is False
    maps = {}
    for name in ('BEFORE', 'AFTER_GENERATE', 'AFTER_CHECK', 'AFTER_CONTROLS'):
        maps[name] = checked_map(members[PREFIX + name + '.json'])
    before, after, checked, final = [maps[name] for name in ('BEFORE', 'AFTER_GENERATE', 'AFTER_CHECK', 'AFTER_CONTROLS')]
    assert set(before) == {row['path'] for row in rows}
    for row in rows:
        actual = before[row['path']]
        assert (actual['git_blob'], actual['bytes'], actual['mode']) == (row['sha'], row['size'], int(row['mode'][-3:], 8))
    assert set(before) == set(after) == set(checked) == set(final)
    changed = sorted(path for path in before if before[path] != after[path])
    assert changed == [GENERATED], changed
    assert checked == after and final == checked
    output = members[PREFIX + 'outputs/' + GENERATED]
    assert after[GENERATED]['mode'] == 0o644
    assert pin(output) == {k: after[GENERATED][k] for k in ('bytes', 'sha256', 'git_blob')}
    result = get(PREFIX + 'RESULT.json')
    assert result['source_input'] == SOURCE and result['source_tree'] == TREE
    assert result['source_input_files'] == FILES and result['source_input_bytes'] == BYTES
    assert result['status'] == 'PASS' and result['native_vm_install_or_worker_executed'] is False
    assert result['changed_after_generation'] == [GENERATED]
    assert result['check_changes'] == [] and result['control_changes'] == []
    assert result['generated_outputs'] == {GENERATED: pin(output)}
    stages = {}
    executable = None
    cwd = None
    for label, seconds in (('generate', 120), ('check', 120), ('controls', 180)):
        stage = get(PREFIX + label + '/RESULT.json')
        assert stage == result['stages'][label]
        if executable is None:
            executable, cwd = stage['argv'][0], stage['cwd']
        assert stage['argv'][0] == executable and stage['cwd'] == cwd
        expected = ['-B', '-m', 'tools.hia_current_base_ndu_profile', '--profile', 'current-base-ndu-v1']
        if label == 'check':
            expected += ['--check']
        if label == 'controls':
            expected = ['-B', 'tools/run_hia_unittest_gate.py', CLASS]
        assert stage['argv'][1:] == expected
        assert stage['timeout_seconds'] == seconds and stage['cleanup_grace_seconds'] == [3, 3]
        assert type(stage['wall_ns']) is int and stage['wall_ns'] >= 0
        assert stage['returncode'] == 0 and stage['successful'] is True
        assert stage['timed_out'] is False and stage['exception'] is None
        assert stage['root_process_reaped'] is True and stage['cleanup_errors'] == []
        assert stage['residual_process_group_after_root_wait'] is False
        assert stage['process_group_present_after_cleanup'] is False
        assert stage['historical_descendant_inventory_complete'] is False
        for stream in ('stdout', 'stderr'):
            assert stage[stream] == pin(members[PREFIX + label + '/' + stream])
        stages[label] = stage
    tests = get(PREFIX + 'TESTS.json')
    assert tests == result['tests']
    assert tests['tests_run'] == 8 and tests['skipped'] == 0 and tests['successful_gate'] is True
    assert tests['selector'] == CLASS
    stderr = members[PREFIX + 'controls/stderr']
    assert tests['stderr'] == pin(stderr)
    assert re.findall(rb'^Ran ([0-9]+) tests? in ', stderr, re.M) == [b'8']
    assert re.search(rb'\nOK\r?\n?\Z', stderr)
    expected_names = {'INPUT_TREE.json', 'PREFLIGHT.json', PREFIX + 'RESULT.json', PREFIX + 'TESTS.json', PREFIX + 'outputs/' + GENERATED}
    expected_names.update(PREFIX + name + '.json' for name in maps)
    expected_names.update(PREFIX + label + '/' + stream for label in stages for stream in ('stdout', 'stderr', 'RESULT.json'))
    assert set(members) == expected_names, sorted(set(members) ^ expected_names)
    new_rows = [dict(path=path, mode='100755' if row['mode'] == 0o755 else '100644', sha=row['git_blob']) for path, row in final.items()]
    return {'status': 'COMPLETE_READBACK_PASS_ORIGINAL_NORMAL_PASS', 'source_head': SOURCE,
            'source_tree': TREE, 'source_files': FILES, 'source_bytes': BYTES,
            'generated_tree': tree_hash(new_rows), 'generated_source_bytes': sum(row['bytes'] for row in final.values()),
            'changed_paths': changed, 'generated_output': pin(output), 'stages': stages,
            'tests': tests, 'whole_wall_ns': result['wall_ns'], 'old_sixteen_controls_executed': False,
            'native_construction_replayed': False, 'whole_cold_qualified': False,
            'installed_worker_qualified': False,
            'cleanup_scope': 'original process group only; historical descendant inventory remains false'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--artifact', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    report = {'schema': 'hepta.current-base-ndu-normal-original-readback.v1', 'run_id': RUN, 'job_id': JOB,
              'source_head': SOURCE, 'source_tree': TREE, 'runner_head': RUNNER, 'product_executed_by_reader': False,
              'status': 'READBACK_RUNNING', 'errors': [], 'members': []}
    captured = {}
    try:
        first = args.archive.stat()
        raw = args.archive.read_bytes()
        last = args.archive.stat()
        assert (first.st_dev, first.st_ino, first.st_size, first.st_mtime_ns, first.st_ctime_ns) == (last.st_dev, last.st_ino, last.st_size, last.st_mtime_ns, last.st_ctime_ns)
        artifact = parse(args.artifact.read_bytes())
        report['artifact_metadata'] = artifact
        report['archive'] = pin(raw)
        assert len(raw) == artifact['size_in_bytes']
        assert artifact['digest'] == 'sha256:' + report['archive']['sha256']
        assert artifact['expired'] is False
        assert artifact['workflow_run']['id'] == RUN and artifact['workflow_run']['head_sha'] == RUNNER
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            seen = set()
            for item in archive.infolist():
                try:
                    name = item.filename
                    path = PurePosixPath(name)
                    assert name not in seen and not path.is_absolute() and '..' not in path.parts
                    seen.add(name)
                    assert not stat.S_ISLNK(item.external_attr >> 16)
                    if item.is_dir():
                        assert item.file_size == 0
                        continue
                    assert str(path) == name
                    data = archive.read(item)
                    assert len(data) == item.file_size
                    row = {'name': name, 'crc32': item.CRC, 'zip_mode': item.external_attr >> 16, **pin(data)}
                    report['members'].append(row)
                    captured[name] = data
                    destination = args.out / 'members' / name
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_bytes(data)
                    assert destination.read_bytes() == data
                except BaseException:
                    report['errors'].append({'member': item.filename, 'error': traceback.format_exc()})
        assert not report['errors']
        original = parse(captured[PREFIX + 'RESULT.json'])
        report['original_status'] = original['status']
        if original['status'] == 'PASS':
            report.update(check_success(captured))
        else:
            report['status'] = 'COMPLETE_BYTES_READBACK_ORIGINAL_FAILED_HOLD'
            report['original_failure'] = original
    except BaseException:
        report['status'] = 'READBACK_REJECTED_OR_INCOMPLETE'
        report['errors'].append({'error': traceback.format_exc()})
    finally:
        report['member_count'] = len(report['members'])
        report['member_bytes'] = sum(item['bytes'] for item in report['members'])
        save(args.out / 'READBACK.json', report)
        save(args.out / 'MEMBERS.json', report['members'])
    print(json.dumps({k: report[k] for k in ('status', 'member_count', 'member_bytes', 'errors')}, sort_keys=True))
    return 0 if report['status'].startswith('COMPLETE_') else 1


if __name__ == '__main__':
    raise SystemExit(main())
