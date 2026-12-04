"""Bind the reviewed source change to comparison-only generated expectations."""
from pathlib import Path
import ast
import base64
import difflib
import hashlib
import importlib.util
import json

BASE = Path(__file__).resolve().parent
ACTUAL = BASE.parent / 'nominal-publication-f24-authoring-v1/complete-artifact/files'
CONTRACT = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
PLAN = 'examples/hia_bootstrap/cold_build_plans/00-semantic-roots.hiacases'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def save(name, raw):
    path = BASE / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)


def encode(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


spec = importlib.util.spec_from_file_location('original_f24_data_pack', BASE.parent / 'f24-original-five-prepare-v1/build_request.py')
data = importlib.util.module_from_spec(spec)
spec.loader.exec_module(data)
rows = json.loads((ACTUAL / 'source-after.json').read_bytes())
assert data.tree_objects(rows)[0] == '2de877afbc69f2f5dd81028499aec3d63f68014c'
by_path = {row['path']: row for row in rows}
overlays = []
for name in ('tools/generate_hia_cold_toolchain_build.py', 'tests/test_hia_cold_construction_front.py'):
    before = (BASE / 'before' / name).read_bytes()
    after = (BASE / 'source' / name).read_bytes()
    assert pin(before) == {key: by_path[name][key] for key in ('bytes', 'sha256', 'git_blob')}
    if not (BASE / 'after' / name).exists():
        save('after/' + name, after)
    else:
        assert (BASE / 'after' / name).read_bytes() == after
    overlays.append({'path': name, 'mode': '100644', 'before': pin(before), 'candidate': pin(after),
                     'encoding': 'utf-8', 'content': after.decode()})
    if name.startswith('tests/'):
        save('tests-forward.diff', ''.join(difflib.unified_diff(before.decode().splitlines(True), after.decode().splitlines(True), fromfile='before/' + name, tofile='after/' + name)).encode())
        save('tests-inverse.diff', ''.join(difflib.unified_diff(after.decode().splitlines(True), before.decode().splitlines(True), fromfile='after/' + name, tofile='before/' + name)).encode())
plan_before = (BASE / 'source-controls-v1/before-semantic-roots.hiacases').read_bytes()
plan_after = (BASE / 'source-controls-v1/after-semantic-roots.hiacases').read_bytes()
assert pin(plan_before) == {key: by_path[PLAN][key] for key in ('bytes', 'sha256', 'git_blob')}
old_contract = (ACTUAL / 'preparation/native-contract-producer.stdout').read_bytes()
assert pin(old_contract)['git_blob'] == by_path[CONTRACT]['git_blob'] == '9c067466f69dcd79786e6462b083aecc7571e387'
old_digest = pin(plan_before)['sha256'].encode()
new_digest = pin(plan_after)['sha256'].encode()
assert old_contract.count(old_digest) == 1
expected_contract = old_contract.replace(old_digest, new_digest)
a, b = json.loads(old_contract), json.loads(expected_contract)
assert a['source_identity']['files'][PLAN] == old_digest.decode()
b['source_identity']['files'][PLAN] = old_digest.decode()
assert a == b
save('expected-only/source-contract.json', expected_contract)
save('expected-only/semantic-roots.hiacases.base64', base64.b64encode(plan_after) + b'\n')
generated = [
    {'path': CONTRACT, 'mode': '100644', 'before': pin(old_contract), 'candidate': pin(expected_contract),
     'encoding': 'utf-8', 'content': expected_contract.decode(), 'write_to_source_permitted': False},
    {'path': PLAN, 'mode': '100644', 'before': pin(plan_before), 'candidate': pin(plan_after),
     'encoding': 'base64', 'content': base64.b64encode(plan_after).decode(), 'write_to_source_permitted': False},
]
expected = {row['path']: row for row in overlays + generated}
after_rows = [{**row, **(expected[row['path']]['candidate'] if row['path'] in expected else {})} for row in rows]
tree = data.tree_objects(after_rows)[0]
save('expected-only/source-after.json', encode(after_rows))
manifest = {
    'schema': 'hepta.hia.policy-source-history.candidate-manifest.v1',
    'base_commit': '19770161b2589ff80457482f96f8006b3da81693',
    'base_tree': '2de877afbc69f2f5dd81028499aec3d63f68014c',
    'before_files': len(rows), 'after_files': len(after_rows),
    'before_bytes': sum(row['bytes'] for row in rows), 'after_bytes': sum(row['bytes'] for row in after_rows),
    'expected_after_tree_comparison_only': tree,
    'overlays': [{key: value for key, value in row.items() if key != 'content'} for row in overlays],
    'generated_comparison_only': [{key: value for key, value in row.items() if key != 'content'} for row in generated],
    'native_source_count_unchanged': 1897, 'qualification_phase_count_unchanged': 60,
    'qualification_nodes_unchanged': 479882,
    'contract_changed_leaves': [['source_identity', 'files', PLAN]],
    'all_f24_nominal_changes_preserved': True,
    'actual_native_authoring_status': 'NOT_RUN',
    'whole_cold_qualified': False, 'installed_qualified': False,
}
save('candidate-manifest.json', encode(manifest))
save('candidate-payload-source.json', encode({'manifest': manifest, 'overlays': overlays, 'generated': generated}))
print(json.dumps(manifest, indent=2))
