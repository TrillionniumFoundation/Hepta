"""Read the complete fixed-author data archive without importing its sources."""
from pathlib import Path, PurePosixPath
import base64
import hashlib
import json
import tarfile
import time

ROOT = Path(__file__).resolve().parent
ARCHIVE_SHA = 'e3e18e7cff71dccc310d4717e8efd402768a13a5e94f1a9d99d11c57a26fbcfd'
BASE_HEAD = '3e09c2e943706e049a8bfdc65a85aaa705ce9e6b'
BASE_TREE = 'a1e9a0546f6a5a4c5932a4d1535f991f50087266'
AFTER_TREE = '54b331580154dbe37902e4cba9ac246a026d9b46'
PATHS = {
    'MANIFEST.in', 'docs/HIA_SELFHOST_CORE_SUPPORT.json',
    'examples/hia_bootstrap/cold_qualification_driver.hepta',
    'tests/test_hia_agent_installed_resources.py', 'tests/test_hia_cold_codec_loops.py',
    'tools/generate_hia_cold_qualification_driver.py', 'tools/hia_selfhost_contract.py',
    'tools/hia_cold_fixed_write_groups.py',
}


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def obj(kind, raw):
    return hashlib.sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).digest()


def merkle(rows):
    root = {}
    for row in rows:
        path = PurePosixPath(row['path'])
        assert not path.is_absolute() and '..' not in path.parts
        level = root
        for part in path.parts[:-1]:
            level = level.setdefault(part, {})
        assert path.name not in level
        level[path.name] = (row['mode'], row['git_blob'])
    def walk(level):
        raw = bytearray()
        for name, value in sorted(level.items(), key=lambda pair: (pair[0] + ('/' if isinstance(pair[1], dict) else '')).encode()):
            if isinstance(value, dict):
                mode, digest = '40000', walk(value)
            else:
                mode, digest = value[0], bytes.fromhex(value[1])
            raw.extend(mode.encode() + b' ' + name.encode() + b'\0' + digest)
        return obj('tree', raw)
    return walk(root).hex()


def main():
    start = time.monotonic_ns()
    archive_raw = (ROOT / 'complete-actual-author-evidence.tar.xz').read_bytes()
    assert len(archive_raw) == 3089312 and pin(archive_raw)['sha256'] == ARCHIVE_SHA
    index_raw = (ROOT / 'evidence-index.json').read_bytes()
    index = json.loads(index_raw)
    assert pin(index_raw)['git_blob'] == '6af44c851d065d144e5a25625e35b3abfa1595b3'
    expected = {row['path']: row for row in index['files']}
    assert len(expected) == 265 and sum(row['bytes'] for row in expected.values()) == 55514770
    expected['evidence-index.json'] = {'mode': 0o644, **pin(index_raw)}
    members = {}
    with tarfile.open(ROOT / 'complete-actual-author-evidence.tar.xz', 'r:xz') as tar:
        for member in tar:
            assert member.isfile() and member.name in expected and member.name not in members
            row = expected[member.name]
            raw = tar.extractfile(member).read()
            assert member.mode == row['mode']
            assert pin(raw) == {key: row[key] for key in ('bytes', 'sha256', 'git_blob')}
            members[member.name] = raw
    assert set(members) == set(expected) and sum(map(len, members.values())) == 55586752
    assert members['evidence-index.json'] == index_raw
    before = json.loads(members['source-before.json'])
    after = json.loads(members['source-after.json'])
    assert len(before) == 8602 and len(after) == 8603
    assert sum(row['bytes'] for row in before) == 563875787
    assert sum(row['bytes'] for row in after) == 563934058
    assert merkle(before) == BASE_TREE and merkle(after) == AFTER_TREE
    bm, am = ({row['path']: row for row in rows} for rows in (before, after))
    assert {name for name in set(bm) | set(am) if bm.get(name) != am.get(name)} == PATHS
    assert set(bm) - set(am) == set() and set(am) - set(bm) == {'tools/hia_cold_fixed_write_groups.py'}
    changes = json.loads(members['candidate-source-changes.json'])
    assert changes['base_commit'] == BASE_HEAD and changes['base_tree'] == BASE_TREE
    assert changes['all_tracked_source_before_after'] is True
    assert {row['after']['path'] for row in changes['changed']} == PATHS
    materialized = []
    for row in changes['changed']:
        for phase, mapping in [('before', bm), ('after', am)]:
            record = row[phase]
            if record is None:
                assert phase == 'before' and row['after']['path'] not in bm
                continue
            raw = base64.b64decode(row[phase + '_base64'], validate=True)
            assert record == mapping[record['path']]
            assert pin(raw) == {key: record[key] for key in ('bytes', 'sha256', 'git_blob')}
            target = ROOT / 'actual-source' / phase / record['path']
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                assert target.read_bytes() == raw
            else:
                target.write_bytes(raw)
            materialized.append({'phase': phase, 'local_path': str(target), **record})
    assert len(materialized) == 15
    reference_before = members['reference-source-before.json']
    assert reference_before == members['reference-source-after.json']
    assert [{key: row[key] for key in ('bytes', 'git_blob', 'mode', 'path', 'sha256')}
            for row in json.loads(reference_before)] == before
    report = json.loads(members['report.json'])
    assert report['passed'] is True and report['authoring_only'] is True
    assert report['base_commit'] == BASE_HEAD and report['base_tree'] == BASE_TREE
    assert report['actual_complete_source_tree'] == AFTER_TREE
    for key in ['whole_cold_qualified', 'whole_native_delivery_qualified', 'installed_package_qualified']:
        assert report[key] is False
    owners = []
    for stage in report['stages']:
        owner_raw = members[stage['label'] + '.owner.json']
        owner = json.loads(owner_raw)
        assert hashlib.sha256(owner_raw).hexdigest() == stage['result']['receipt_sha256']
        assert all(value == stage['result'][key] for key, value in owner.items())
        assert owner['returncode'] == stage['result']['supervisor_returncode'] == 0
        assert owner['status'] == 'OWNED_PROCESS_COMPLETED' and not owner['timed_out']
        assert owner['qualification_seconds'] == (60 if stage['label'] == 'cold-fixed-write-source-controls' else 180)
        cleanup = owner['cleanup']
        assert owner['cleanup_seconds'] == 3 and owner['exit_observed_before_deadline']
        assert cleanup['complete'] and cleanup['leader_reaped'] and cleanup['observed_echild']
        assert not cleanup['errors'] and not cleanup['remaining_direct_children'] and not cleanup['deadline_exceeded']
        for child in owner['direct_and_adopted_children']:
            assert any(event['kind'] == 'owned_child_reaped'
                       and (event['pid'], event['start_ticks']) == (child['pid'], child['start_ticks'])
                       for event in owner['events'])
        owners.append({'label': stage['label'], 'raw': pin(owner_raw), 'wrapper_elapsed_ns': stage['wrapper_elapsed_ns'],
                       'qualification_seconds': owner['qualification_seconds'], 'cleanup': cleanup,
                       'historical_descendant_inventory_complete': owner['historical_descendant_inventory_complete']})
    assert len(owners) == 3
    control_text = members['cold-fixed-write-source-controls.stderr'].decode()
    assert control_text.endswith('\nRan 9 tests in 8.585s\n\nOK\n')
    assert len([line for line in control_text.splitlines() if line.startswith('test_') and line.endswith(' ... ok')]) == 9
    original_calls = report['actual_native_driver_encoding_projection_codegen_packing']
    assert len(original_calls) == 8
    remote = '/home/qian-qi/HeptaRuntimeTasks/hia-f26-cold-fixed-writes-a0c846c577cc-v2/source-authoring-v2/evidence/'
    for call in original_calls:
        assert call['returncode'] == 0
        for stream, row in call['raw_files'].items():
            assert row['path'].startswith(remote)
            raw = members[row['path'][len(remote):]]
            assert pin(raw) == {key: row[key] for key in ('bytes', 'sha256', 'git_blob')}
    assert original_calls[0]['stdout']['bytes'] == 1045964
    assert original_calls[1]['input']['bytes'] == 1045973 < 1048576
    assert original_calls[-1]['stdout']['bytes'] == 363045
    out = {'schema': 'hepta.fixed-write.actual-author-local-full-readback.v1', 'passed': True,
           'archive': pin(archive_raw), 'members': len(members), 'raw_bytes': sum(map(len, members.values())),
           'all_complete_original_bytes_modes_verified': True, 'base_head': BASE_HEAD,
           'base_tree_recomputed': BASE_TREE, 'candidate_tree_recomputed': AFTER_TREE,
           'before_files': len(before), 'after_files': len(after), 'exact_changed_paths': sorted(PATHS),
           'complete_change_bytes_materialized': materialized, 'reference_all_bytes_and_nine_field_stamps_unchanged': True,
           'source_controls': {'methods': 9, 'seconds': 8.585, 'codec_three_explicit_historical_view_wiring_modified': True,
                               'frame_five_original_unchanged': True, 'resource_method_original_unchanged': True},
           'owners': owners, 'native_driver_calls_full_streams_bound': len(original_calls),
           'actual_projector_input_bytes': 1045973, 'original_1MiB_bound_unchanged': True,
           'native_executed_by_reader': False, 'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
           'installed_package_qualified': False, 'elapsed_ns': time.monotonic_ns() - start}
    (ROOT / 'local-complete-readback.json').write_text(json.dumps(out, indent=2, sort_keys=True) + '\n')
    print(json.dumps({key: out[key] for key in ('passed', 'members', 'raw_bytes', 'base_tree_recomputed', 'candidate_tree_recomputed', 'elapsed_ns')}))


if __name__ == '__main__':
    main()
