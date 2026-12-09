from pathlib import Path
import hashlib
import json
import stat
import tarfile

ROOT = Path('/tmp/hia-runtime767-ai395-source-author-96e358/source-evidence-readback-v1')
FILES = ROOT / 'originals-28'

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def strict(raw):
    def pairs(rows):
        out = {}
        for key, value in rows:
            assert key not in out, key
            out[key] = value
        return out
    return json.loads(raw, object_pairs_hook=pairs)

def gid(kind, raw):
    return hashlib.sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()

def tree(rows):
    root = {}
    for path, row in rows.items():
        parts = path.split('/')
        assert all(part not in ('', '.', '..') for part in parts)
        node = root
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        assert parts[-1] not in node
        node[parts[-1]] = (row['mode'], row['git_blob'])
    def walk(node):
        entries = []
        for name, value in node.items():
            if isinstance(value, dict):
                mode, sha, key = '40000', walk(value), name.encode() + b'/'
            else:
                mode, sha = value
                key = name.encode()
            entries.append((key, mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(sha)))
        return gid('tree', b''.join(raw for _, raw in sorted(entries)))
    return walk(root)

def owner(row):
    assert row['complete'] and row['observed_echild']
    assert row['external_operator_unit_cleanup_required'] is False
    assert all(row[key] == [] for key in ('errors', 'live_children_killed', 'remaining_direct_children', 'interrupted_signals'))
    assert row['elapsed_seconds'] <= 3

archive_path = ROOT / 'originals.tar.xz'
archive_raw = archive_path.read_bytes()
assert pin(archive_raw) == {'bytes': 3965576, 'sha256': '5e426cda91bd5eee28be3365ea7eb6ae739b0dfde08df9bd637020dd183c43a8'}
with tarfile.open(archive_path) as archive:
    members = archive.getmembers()
    assert len(members) == len({row.name for row in members}) == 29
    assert all(row.isfile() and not row.name.startswith('/') and '..' not in Path(row.name).parts for row in members)
    bodies = {row.name: archive.extractfile(row).read() for row in members}
    manifest = strict(bodies['MANIFEST.json'])
    assert pin(bodies['MANIFEST.json']) == {'bytes': 9723, 'sha256': '9a9de37cb91492c4ae4ec644a29c0f0e5f85f1bfd75c5f56ac07c3edd32382ba'}
    assert manifest['original_file_count'] == len(manifest['files']) == 28
    assert manifest['original_bytes'] == sum(row['bytes'] for row in manifest['files']) == 42940833
    assert set(bodies) == {'MANIFEST.json'} | {row['path'] for row in manifest['files']}
    for row in manifest['files']:
        body = bodies[row['path']]
        assert pin(body) == {key: row[key] for key in ('bytes', 'sha256')}
        assert body == (FILES / row['path']).read_bytes()
        assert stat.S_ISREG(row['original_physical'][2]) and row['original_physical'][3] == 1
result = strict(bodies['originals/RESULT.json'])
assert pin(bodies['originals/RESULT.json']) == {'bytes': 30504, 'sha256': '65a781ddc0ea803d9b74d1fa07c115f6c5991f8a71806941c5d1a0296d2add87'}
assert result['status'] == 'READY_PRIVATE_FINAL_RUNTIME_SOURCE'
assert result['wall_seconds'] == 46.006108093075454 < result['qualification_budget_seconds'] == 1200
assert result['files'] == 30976 and result['bytes'] == 1222398886
assert result['commit'] == '767f97a6d224611545b3e0f41c379ad326c5916a'
assert result['tree'] == '4e4ba027318c86545daaaacf4bb9aad1c8da5b0c'
assert result['parents'] == ['73d66a1dfc2d38d0a865e1f40544bdaa9ab9f5c1']
assert result['reference_tree'] == '80735d70ccf6729b449a769de3fad19449752779'
assert bodies['originals/INPUTS.json'] == bodies['originals/INPUTS_AFTER.json']
assert pin(bodies['originals/INPUTS.json']) == result['input_manifest'] == result['terminal_input_manifest']
assert pin(bodies['reference73/INPUTS.json']) == result['reference_manifest'] == result['reference_before']['physical_manifest']
current = strict(bodies['originals/INPUTS.json'])
prior = strict(bodies['reference73/INPUTS.json'])
assert len(current) == len(prior) == 30976 and set(current) == set(prior)
assert sum(row['bytes'] for row in current.values()) == sum(row['bytes'] for row in prior.values()) == 1222398886
assert tree(current) == result['tree'] and tree(prior) == result['reference_tree']
current_inodes = {(row['physical'][0], row['physical'][1]) for row in current.values()}
prior_inodes = {(row['physical'][0], row['physical'][1]) for row in prior.values()}
assert len(current_inodes) == len(current) and len(prior_inodes) == len(prior) and current_inodes.isdisjoint(prior_inodes)
for rows in (current, prior):
    for row in rows.values():
        assert stat.S_ISREG(row['physical'][3]) and row['physical'][4] == 1
        assert row['bytes'] == row['physical'][2]
        assert row['mode'] == ('100755' if row['physical'][3] & 0o111 else '100644')
logical = lambda row: {key: row[key] for key in ('bytes', 'sha256', 'git_blob', 'mode')}
changed = sorted(path for path in current if logical(current[path]) != logical(prior[path]))
assert changed == ['.github/hia-common-source-tuple.json', '.github/hia-current-native-candidate.json']
assert bodies['originals/COMMIT.raw'] == bodies['transport/COMMIT.raw']
assert pin(bodies['originals/COMMIT.raw']) == result['raw_commit']
assert gid('commit', bodies['originals/COMMIT.raw']) == result['commit']
assert gid('commit', bodies['reference73/COMMIT.raw']) == result['parents'][0]
header = bodies['originals/COMMIT.raw'].split(b'\n\n', 1)[0].splitlines()
assert [line[7:].decode() for line in header if line.startswith(b'parent ')] == result['parents']
assert [line[5:].decode() for line in header if line.startswith(b'tree ')] == [result['tree']]
logs = bodies['originals/logs/read-final-complete-tree.log'].split(b'\0')
assert logs.pop() == b''
assert len(logs) == 30976
listed = {}
for line in logs:
    header, path = line.split(b'\t', 1)
    mode, kind, sha = header.decode().split(' ')
    path = path.decode()
    assert kind == 'blob' and path not in listed
    listed[path] = (mode, sha)
assert set(listed) == set(current)
assert all(listed[path] == (row['mode'], row['git_blob']) for path, row in current.items())
assert result['command_count'] == len(result['commands']) == 14
for row in result['commands']:
    assert row['exit_code'] == 0
    assert pin(bodies['originals/logs/' + row['label'] + '.log']) == row['log']
    owner(row['process_ownership'])
owner(result['process_cleanup_before_source_reread'])
owner(result['terminal_process_ownership'])
for flag in ('complete_tree_modes_and_full_bytes_verified', 'inputs_unchanged', 'original_object_store_metadata_unchanged',
             'reference_source_and_metadata_unchanged', 'source_physical_identities_new',
             'source_two_complete_physical_captures_identical', 'terminal_complete_successor_source_unchanged'):
    assert result[flag] is True
for name in changed:
    body = bodies['transport/' + Path(name).name]
    assert pin(body) == result['tuple_changes'][name]['after']
    assert pin(body) == {key: current[name][key] for key in ('bytes', 'sha256')}
    assert gid('blob', body) == current[name]['git_blob']
    assert result['tuple_changes'][name]['before'] == {key: prior[name][key] for key in ('bytes', 'sha256')}
    assert body == Path('/tmp/hia-runtime-after-clean73-authors-96e358/source-review-originals-v1/AFTER-' + Path(name).name).read_bytes()
assert bodies['transport/COMMIT.raw'] == Path('/tmp/hia-runtime-after-clean73-authors-96e358/source-review-originals-v1/COMMIT.raw').read_bytes()
assert pin(bodies['observer/prepare-runtime767-ai395-source-v1.py']) == {'bytes': 23820, 'sha256': 'df1dc34a64a2554023f6f8f03cc2cac8f22c315e6d9d3167474895094fd150b0'}
claims = result['claims']
assert claims['source_preparation_only'] and claims['actual_existing_commit_imported_not_recreated']
for key in ('default_main_or_production_changed', 'desktop_physical_manifest_reused_as_AI_identity',
            'historical_original600_qualified', 'native_workspace_campaign_qualified', 'public_ref_changed', 'rust_release_qualified'):
    assert claims[key] is False
collector = strict((ROOT / 'RESULT.json').read_bytes())
assert collector['status'] == 'COMPLETE' and collector['pure_data_only'] and collector['product_or_git_execution_count'] == 0
assert collector['archive'] == pin(archive_raw) and collector['manifest'] == pin(bodies['MANIFEST.json'])
report = {
    'schema': 'hepta.audit.root-runtime767-AI-complete-readback.v1',
    'passed_data_review': True, 'archive': pin(archive_raw), 'manifest': pin(bodies['MANIFEST.json']),
    'source_result': pin(bodies['originals/RESULT.json']), 'complete_original_count': 28,
    'complete_original_bytes': 42940833, 'archive_member_count': 29,
    'all_complete_maps_and_raw_commit_git_objects_rebuilt': True,
    'source_files': 30976, 'source_bytes_identified': 1222398886,
    'all_new_inodes_unique_and_disjoint_from_reference': True,
    'complete_source_capture_before_after_equal': True,
    'only_logical_changed_paths': changed,
    'both_actual_tuple_bodies_equal_independent_Desktop_materialization': True,
    'complete_14_command_log_pins_checked': True, 'strict_process_owners': 16,
    'actual_source_preparation_seconds': result['wall_seconds'], 'original_budget_seconds': 1200,
    'root_all_1_22_GB_repository_bodies_read': False,
    'product_executed_by_this_review': False, 'Runtime_publication_or_product_qualification': False,
    'whole_product_qualified': False,
}
target = ROOT / 'ROOT-COMPLETE-READBACK.json'
target.write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
print(json.dumps({'path': str(target), **pin(target.read_bytes())}))
