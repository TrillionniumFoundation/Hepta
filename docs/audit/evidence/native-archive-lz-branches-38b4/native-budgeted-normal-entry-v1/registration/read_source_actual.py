"""Independent standard-library readback of the actual new catalog observation."""
from pathlib import Path
import ast
import hashlib
import json
import os
import stat

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent / 'source'
ACTUAL = HERE / 'source-attempt002'
OUT = HERE / 'readback001'
CATALOGS = ('docs/HIA_NATIVE_SOURCE_AUTHORITY.json', 'docs/HIA_COLD_NATIVE_SOURCE_FILES.json')
PROJECTOR = 'examples/hia_bootstrap/native_budgeted_core_projector.hepta'

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def identity(s):
    return [s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid, s.st_nlink,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns]

def capture(path):
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode) and not path.is_symlink(), path
    with path.open('rb') as f:
        assert identity(before) == identity(os.fstat(f.fileno()))
        raw = f.read()
        assert identity(before) == identity(os.fstat(f.fileno()))
    assert identity(before) == identity(path.lstat())
    return raw, {'pin': pin(raw), 'physical': identity(before)}

def canonical(value):
    return (json.dumps(value, indent=2, ensure_ascii=True, allow_nan=False) + '\n').encode('ascii')

def declared(raw, name):
    nodes = [n for n in ast.parse(raw).body if isinstance(n, ast.Assign)
             and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]
    assert len(nodes) == 1
    return ast.literal_eval(nodes[0].value)

def main():
    OUT.mkdir(mode=0o700, exist_ok=False)
    result = json.loads((ACTUAL / 'RESULT.json').read_bytes())
    before = json.loads((ACTUAL / 'BEFORE.json').read_bytes())
    after = json.loads((ACTUAL / 'AFTER.json').read_bytes())
    assert result['status'] == 'PASS' and result['source_file_count'] == len(before) == len(after) == 284
    assert set(before) == set(after)
    assert [row['label'] for row in result['calls']] == ['generate', 'check', 'controls']
    assert result['native_calls'] == 0 and result['normal_prepare_run'] is False
    assert result['full_package_controls_run'] is False and result['cold_qualified'] is False
    assert result['changed_paths'] == sorted(CATALOGS)
    assert sorted(n for n in before if before[n] != after[n]) == sorted(CATALOGS)
    captures = {}
    full_tree = json.loads((HERE / 'PUBLIC_TREE.json').read_bytes())
    public = {row['path']: row for row in full_tree['tree'] if row['type'] == 'blob'}
    assert full_tree['sha'] == '83b1084186303481405f5182adc04f62ae8af76c' and not full_tree['truncated']
    for name, expected in after.items():
        raw, current = capture(ROOT / name)
        assert current == expected, name
        assert current['pin']['git_blob'] == public[name]['sha']
        assert current['pin']['bytes'] == public[name]['size']
        captures[name] = current
    streams = {}
    for row in result['calls']:
        assert row['returncode'] == 0 and row['timeout_seconds'] == 30
        assert 0 < row['elapsed_ns'] < 30_000_000_000
        assert row['argv'][1:4] == ['-I', '-S', '-B']
        for stream in ('stdout', 'stderr'):
            name = row['label'] + '.' + stream
            raw = (ACTUAL / name).read_bytes()
            assert pin(raw) == row[stream]
            streams[name] = pin(raw)
    assert (ACTUAL / 'generate.stdout').read_bytes() == (ACTUAL / 'check.stdout').read_bytes()
    log = (ACTUAL / 'controls.stderr').read_text()
    assert log.count(' ... ok\n') == 8 and '\nRan 8 tests in ' in log and log.endswith('\nOK\n')
    assert 'skipped' not in log.lower() and 'FAILED' not in log
    profile = (ROOT / 'tools/hia_native_budgeted_core_pipeline_native_profile.py').read_bytes()
    catalog_relations = {}
    for name, field, count, parent_count, parent_pin_name in (
            (CATALOGS[0], 'paths', 1920, 1919, 'PARENT_AUTHORITY'),
            (CATALOGS[1], 'files', 1919, 1918, 'PARENT_COLD_FILES')):
        old = (ACTUAL / ('before-' + Path(name).name)).read_bytes()
        new = (ACTUAL / ('after-' + Path(name).name)).read_bytes()
        assert pin(old) == before[name]['pin'] and pin(new) == after[name]['pin']
        old_value, new_value = json.loads(old), json.loads(new)
        assert canonical(old_value) == old and canonical(new_value) == new
        assert len(old_value[field]) == parent_count and len(new_value[field]) == count
        assert old_value[field] == sorted(set(old_value[field]))
        assert new_value[field] == sorted(set(new_value[field]))
        assert new_value[field].count(PROJECTOR) == 1 and PROJECTOR not in old_value[field]
        inverse = dict(new_value, **{field: [n for n in new_value[field] if n != PROJECTOR]})
        assert canonical(inverse) == old
        assert (len(old), hashlib.sha256(old).hexdigest()) == declared(profile, parent_pin_name)
        catalog_relations[name] = {'before': pin(old), 'after': pin(new), 'complete_inverse': True}
    a = json.loads((ROOT / CATALOGS[0]).read_bytes())['paths']
    c = json.loads((ROOT / CATALOGS[1]).read_bytes())['files']
    assert set(a) == set(c) | {'docs/HIA_SELFHOST_CORE_SUPPORT.json'}
    wrappers = {}
    for kind, new_path, previous_path, name in (
            ('prepare', 'tools/hia_native_budgeted_core_pipeline_native_prepare.py',
             'tools/hia_private_header_core_pipeline_native_prepare.py', 'PREPARE_EDITS'),
            ('worker', 'tools/generate_hia_native_budgeted_core_worker_sources.py',
             'tools/generate_hia_private_header_core_worker_sources.py', 'WORKER_EDITS')):
        current = (ROOT / new_path).read_bytes()
        previous = (ROOT / previous_path).read_bytes()
        restored = current
        edits = declared(profile, name)
        for old, new, count in reversed(edits):
            assert restored.count(new.encode()) == count
            restored = restored.replace(new.encode(), old.encode(), count)
        assert restored == previous
        replay = previous
        for old, new, count in edits:
            assert replay.count(old.encode()) == count
            replay = replay.replace(old.encode(), new.encode(), count)
        assert replay == current
        wrappers[kind] = {'current': pin(current), 'predecessor': pin(previous), 'whole_inverse': True}
    prior = json.loads((HERE / 'source-attempt001/RESULT.json').read_bytes())
    prior_before = json.loads((HERE / 'source-attempt001/BEFORE.json').read_bytes())
    prior_after = json.loads((HERE / 'source-attempt001/AFTER.json').read_bytes())
    assert prior['status'] == 'FAIL' and prior_before == prior_after and prior['changed_paths'] == []
    assert len(prior['calls']) == 1 and prior['calls'][0]['returncode'] == 1
    prior_error = (HERE / 'source-attempt001/generate.stderr').read_bytes()
    assert pin(prior_error) == prior['calls'][0]['stderr']
    assert b"ModuleNotFoundError: No module named 'tools.build_hia_native_distribution'" in prior_error
    for name, expected in captures.items():
        assert capture(ROOT / name)[1] == expected
    value = {'schema': 'hepta.audit.native-budgeted-catalog-independent-readback.v1',
             'status': 'PASS', 'source': '5cb6a81861295e3a7072ead12993a7e5093e3cf5',
             'source_files': 284, 'all_actual_current_physical_and_public_bytes_equal': True,
             'source_calls': 3, 'data_tests': 8, 'skipped': 0, 'native_calls': 0,
             'streams': streams, 'catalogs': catalog_relations, 'wrappers': wrappers,
             'original_missing_dependency_failure_retained': True,
             'old_failure_no_source_changes': True, 'old_failure_was_before_catalog_write': True,
             'full_package_rebound': False, 'native_contract_regenerated': False,
             'normal_prepare_run': False, 'cold_qualified': False}
    (OUT / 'READBACK.json').write_text(json.dumps(value, sort_keys=True, indent=2) + '\n')
    (OUT / 'FILES.json').write_text(json.dumps(captures, sort_keys=True, indent=2) + '\n')
    print(json.dumps(value, sort_keys=True))

if __name__ == '__main__':
    main()
