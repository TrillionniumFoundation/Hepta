"""Compare already observed F25 and F26 originals without rerunning either gate."""
from pathlib import Path
import hashlib
import json
import zipfile

ROOT = Path(__file__).parent


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


pass_raw = (ROOT / 'reference/f25-pass-read.json').read_bytes()
inventory_raw = (ROOT / 'reference/f25-all-members-readback.json').read_bytes()
assert pin(pass_raw)['git_blob'] == 'e53925f6bcca6f5a1025cec2387ddbee0cdea965'
assert pin(inventory_raw)['git_blob'] == '0cf592c805a1b6862d216efa5c615c3b6f15d9ba'
old = json.loads(pass_raw)
old_inv = json.loads(inventory_raw)['members']
new = json.loads((ROOT / 'semantic-readback.json').read_bytes())
new_inv = json.loads((ROOT / 'all-raw-members.json').read_bytes())


def one(rows, suffix):
    matches = [r for r in rows if r['path'].endswith(suffix)]
    assert len(matches) == 1
    return matches[0]


same_members = []
with zipfile.ZipFile(ROOT / 'original.zip') as archive:
    base = next(n[:-len('supervisor.json')] for n in archive.namelist() if n.endswith('/complete/supervisor.json'))
    freeze_path = base[:-len('complete/')] + 'qualification-source-freeze.json'
    freeze = pin(archive.read(freeze_path))
    old_freeze = next(r for r in old_inv if '/complete-VM-' in r['path'] and r['path'].endswith('/qualification-source-freeze.json'))
    assert freeze == {k: old_freeze[k] for k in ('bytes', 'sha256', 'git_blob')}
    timing = {}
    for role in new['children']:
        runtime = json.loads(archive.read(base + role + '/observation/runtime.json'))
        before = old['children'][role]
        assert all(runtime[k] == before['runtime'][k] for k in ('executable', 'implementation', 'version'))
        assert new['children'][role]['original_timeout_seconds'] == before['timeout_seconds']
        timing[role] = {
            'F25_elapsed_seconds': before['elapsed_seconds'],
            'F26_elapsed_seconds': new['children'][role]['elapsed_seconds'],
            'F25_complete_cases': before['cases'],
            'F26_complete_cases': 3850 if role == 'derived7574-vm' else before['cases'],
            'F25_exit_code': before['exit_code'],
            'F26_exit_code': new['children'][role]['exit_code'],
            'exact_reported_python': {k: runtime[k] for k in ('executable', 'implementation', 'version')},
            'original_budget_seconds': before['timeout_seconds'],
            'wall_ratio_for_same_complete_cases_only': None if role == 'derived7574-vm'
                else new['children'][role]['elapsed_seconds'] / before['elapsed_seconds'],
        }
        for leaf in ['planned.json'] + ([] if role == 'derived7574-vm' else ['observations.jsonl', 'public-observations.jsonl']):
            suffix = '/complete/' + role + '/observation/' + leaf
            a, b = one(old_inv, suffix), one(new_inv, suffix)
            assert all(a[k] == b[k] for k in ('bytes', 'sha256', 'git_blob'))
            same_members.append({'suffix': suffix, **{k: a[k] for k in ('bytes', 'sha256', 'git_blob')}})

report = {
    'schema': 'hepta.source49.f25-f26-existing-original-comparison.v1',
    'F25_source': old['source_commit'],
    'F26_source': '3e09c2e943706e049a8bfdc65a85aaa705ce9e6b',
    'F25_original_data_inputs': {'pass_report': pin(pass_raw), 'full_inventory': pin(inventory_raw)},
    'F26_original_data_inputs': {'semantic_report': pin((ROOT / 'semantic-readback.json').read_bytes()),
                                'full_inventory': pin((ROOT / 'all-raw-members.json').read_bytes())},
    'whole_130_source_freeze_bytes_identical': freeze,
    'same_complete_member_pins': same_members,
    'reported_python_build_executable_and_implementation_all_six_children_identical': True,
    'timings': timing,
    'F25_matrix_wall_seconds': old['capture_wall_seconds'],
    'F26_matrix_wall_seconds': new['supervisor']['wall_seconds'],
    'original_shared_budget_seconds': 1800,
    'F25_result': 'PASS', 'F26_result': 'FAIL_SHARED_DEADLINE',
    'neither_gate_reexecuted': True,
    'neither_original_execution_result_reclassified': True,
    'no_native_or_artifact_execution': True,
    'qualification_does_not_transfer_between_heads': True,
    'inference': 'The observed Source49 failure is not accompanied by changed bytes in its exact 130-source qualification domain, its full planned case lists, or its reported Python build. Wall-time differences are already present in both full reference-oracle runs and the complete 248-case VM run before the final incomplete VM matrix. These observations alone do not identify CPU contention, hardware, GC, or another cause.',
    'not_a_paired_performance_experiment': True,
}
raw = (json.dumps(report, sort_keys=True, indent=2) + '\n').encode()
with (ROOT / 'f25-f26-same-source-comparison.json').open('xb') as out:
    out.write(raw)
print(json.dumps({'report': pin(raw), 'equal_complete_member_pins': len(same_members),
                  'same_freeze': freeze, 'timings': timing}))
