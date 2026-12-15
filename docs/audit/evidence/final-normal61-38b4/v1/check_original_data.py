"""Read the original normal preparation artifact as data; execute no product."""
from pathlib import Path, PurePosixPath
import ast
import gzip
import hashlib
import json
import zipfile

ROOT = Path(__file__).resolve().parent
BEFORE_TREE = 'd62ba5cbf0c34b6c2cd15e7ce6b7713ca0d4b2df'
AFTER_TREE = '1c8a5caf317421b486277a752763c17ecbdf3707'
HEAD = '1c4823c96d1223ced35020124fc4467e92bdf9c5'
CONTRACT = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'


def git_hash(kind, raw):
    return hashlib.sha1(kind.encode()+b' '+str(len(raw)).encode()+b'\0'+raw).hexdigest()


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(), 'git_blob': git_hash('blob', raw)}


def tree_hash(rows):
    root = {}
    for row in rows:
        name = row['path']
        path = PurePosixPath(name)
        assert not path.is_absolute() and '..' not in path.parts and str(path) == name
        assert row['mode'] in ('100644', '100755') and len(row['git_blob']) == 40
        directory = root
        for part in path.parts[:-1]:
            directory = directory.setdefault(part, {})
            assert isinstance(directory, dict)
        assert path.name not in directory
        directory[path.name] = (row['mode'], row['git_blob'])
    def emit(directory):
        records = []
        for name, value in directory.items():
            nested = isinstance(value, dict)
            mode, digest = ('40000', emit(value)) if nested else value
            records.append(((name+'/' if nested else name).encode(), mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(digest)))
        return git_hash('tree', b''.join(raw for _, raw in sorted(records)))
    return emit(root)


def main():
    with zipfile.ZipFile(ROOT/'ORIGINAL_ARTIFACT.zip') as archive:
        names = archive.namelist()
        assert len(names) == len(set(names)) == 344
        original = {name: archive.read(name) for name in names}
    result = json.loads(original['RESULT.json'])
    preparation = json.loads(original['preparation/report.json'])
    fresh = json.loads(original['fresh-preseed/report.json'])
    before_raw = gzip.decompress(original['SOURCE_BEFORE.json.gz'])
    after_raw = gzip.decompress(original['SOURCE_AFTER.json.gz'])
    before, after = json.loads(before_raw), json.loads(after_raw)
    assert len(before) == len(after) == 11344
    assert sum(row['bytes'] for row in before) == sum(row['bytes'] for row in after) == 722051881
    assert tree_hash(before) == BEFORE_TREE and tree_hash(after) == AFTER_TREE
    assert [row['path'] for row in before] == [row['path'] for row in after]
    changes = [{'path': b['path'], 'before': a, 'after': b} for a, b in zip(before, after) if a != b]
    assert len(changes) == 1 and changes[0]['path'] == CONTRACT
    assert result['changed_sources'] == changes
    contract_raw = original['generated/'+CONTRACT]
    contract = json.loads(contract_raw)
    assert pin(contract_raw) == {k: changes[0]['after'][k] for k in ('bytes', 'sha256', 'git_blob')}
    after_index = {row['path']: row for row in after}
    identities = contract['source_identity']['files']
    assert len(identities) == 1912 and CONTRACT not in identities
    assert all(after_index[name]['sha256'] == digest for name, digest in identities.items())
    assert result['source_head'] == HEAD and result['before_source_tree'] == BEFORE_TREE
    assert result['prepared_tree'] == AFTER_TREE and result['status'] == 'PASS'
    assert result['environment']['run_id'] == '49641799235'
    assert result['environment']['run_attempt'] == '1'
    assert result['environment']['trigger_head'] == 'efd92661eda7608c5a8df5ca8dc69323eb20d921'
    for field in ('all_captured_inputs_attempted', 'all_changes_within_original_native_prepare_outputs',
                  'authority_unchanged', 'fresh_preseed_attempted', 'fresh_preseed_passed',
                  'head_index_unchanged', 'inner_preparation_passed', 'native_contract_generated',
                  'native_preparation_attempted', 'preseed_source_unchanged', 'preseed_unchanged',
                  'runner_unchanged', 'source_control_actual_map_matches'):
        assert result[field] is True, field
    assert result['postflight_errors'] == [] and result['source_modified'] is True
    assert result['changed_source_bytes_preserved'] == 1 and result['native_source_count'] == 1913
    assert result['whole_cold_qualified'] is False and result['whole_native_delivery_qualified'] is False
    assert len(result['calls']) == 2
    for call in result['calls']:
        assert call['returncode'] == 0 and call['timed_out'] is False
        assert call['leader_reaped'] and call['process_group_absent'] and call['echild']
        assert call['waitpid'] is None
    assert result['runner_before'] == result['runner_after']
    for name, expected in result['runner_before']['files'].items():
        assert pin(original['runner/'+name]) == {k: expected[k] for k in ('bytes', 'sha256', 'git_blob')}
    for name, field in [('SOURCE_BEFORE.json.gz', 'source_before'), ('SOURCE_AFTER.json.gz', 'source_after')]:
        raw = gzip.decompress(original[name])
        expected = result[field]
        assert len(raw) == expected['bytes'] and hashlib.sha256(raw).hexdigest() == expected['sha256']
        assert expected['errors'] == expected['unknown'] == []
    assert original['PRESEED_PHYSICAL_BEFORE.json.gz'] == original['PRESEED_PHYSICAL_AFTER.json.gz']
    assert before_raw == gzip.decompress(original['PRESEED_SOURCE_AFTER.json.gz'])
    captured_before, captured_after = result['captured_inputs_before'], result['captured_inputs_after']
    assert set(captured_before) == set(captured_after)
    for name, expected in captured_before.items():
        actual = captured_after[name]
        assert expected['pin'] == actual['pin'], name
        if expected['physical_identity_required']:
            assert expected['stamp'] == actual['stamp'], name
    assert fresh['passed'] and fresh['target_or_successor_compiler_used'] is False
    assert fresh['historical_qualification_reused'] is False
    assert len(fresh['invocations']) == 61
    assert all(call['returncode'] == 0 for call in fresh['invocations'])
    assert len(fresh['products']) == 6
    for name, value in fresh['products'].items():
        actual = pin(original['fresh-preseed/products/'+name])
        assert all(actual[k] == value[k] for k in ('bytes', 'sha256'))
    assert preparation['passed'] and len(preparation['calls']) == 11
    assert preparation['base_commit'] == HEAD and preparation['source_count'] == 1913
    assert preparation['phase_count'] == 60 and preparation['plan_regeneration_twice_exact']
    assert preparation['native_producer'] == fresh['products']['hia-source-contract']
    assert preparation['native_contract'] == {k: pin(contract_raw)[k] for k in ('bytes', 'sha256')}
    assert preparation['changed_sources'] == [CONTRACT] and preparation['changed_development_artifacts'] == []
    assert preparation['target_or_successor_compiler_used'] is False
    labels = None
    for node in ast.parse(original['runner/observe_native_prepare.py']).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'EXPECTED_CALL_LABELS' for t in node.targets):
            labels = ast.literal_eval(node.value)
    assert labels is not None and tuple(call['label'] for call in preparation['calls']) == labels
    for call in preparation['calls']:
        owner = call['process_ownership']
        assert call['returncode'] == 0 and owner['preparation_completed'] and not owner['timed_out']
        assert owner['cleanup']['complete'] and owner['cleanup']['observed_echild']
    for path, field in [('fresh-preseed/report.json', 'fresh_preseed'), ('preparation/report.json', 'preparation_report')]:
        actual, expected = pin(original[path]), result[field]
        assert all(actual[k] == expected[k] for k in ('bytes', 'sha256'))
    report = {
        'schema': 'hepta.root.normal61-original-predicate-review.v1', 'status': 'ORIGINAL_NORMAL_PASS_RECONFIRMED',
        'run_id': 49641799235, 'job_id': 152890420155, 'attempt': 1,
        'source_head': HEAD, 'before_tree': BEFORE_TREE, 'prepared_tree': AFTER_TREE,
        'files': len(after), 'bytes': sum(row['bytes'] for row in after),
        'full_before_after_merkle_checked': True, 'original_runner_files_rechecked': True,
        'complete_original_members_read': len(original), 'original_result': pin(original['RESULT.json']),
        'fresh_preseed_calls': 61, 'normal_preparation_calls': 11, 'phase_count': 60,
        'native_contract_sources_matching_actual_after': len(identities), 'changed_sources': changes,
        'source_inputs_and_physical_identity_within_original_run_checked': True,
        'wall_seconds': result['wall_seconds'], 'product_reexecuted': False,
        'new_physical_full_repository_read': False, 'whole_cold_qualified': False,
        'next': 'Freeze the actual produced contract; bind a new package to that real complete source, then obtain its original source and native prerequisites.'
    }
    (ROOT/'ROOT_PREDICATE_REVIEW.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
