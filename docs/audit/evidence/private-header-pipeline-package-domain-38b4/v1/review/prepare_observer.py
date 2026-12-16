"""Bind the retained five-data-control owner to the explicit 1919 source."""
import ast
import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path('/tmp/hia-private-header-pipeline-package-domain-001')
OLD = Path('/tmp/hia-current-core-pipeline-package-domain-002/observe_data_controls.py')

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def document(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()

recovery_raw = (ROOT / 'review/RECOVERY.json').read_bytes()
recovery = json.loads(recovery_raw)
assert recovery['status'] == 'PASS'
expected = json.loads((ROOT / 'review/EXPECTED_SOURCES.json').read_bytes())
assert len(expected) == 299 and sum(row['bytes'] for row in expected.values()) == 7759379
config = {
    'schema': 'hepta.private-header-core-pipeline-package-data-controls.inputs.v1',
    'source_base': '677e5c9fd7ebff6d91adbbfa2abe14c3888ce5c9',
    'source_candidate': '188b63b545d58d63db9e32061e982fd922ded3ed',
    'source_tree': '74bf6f836d1ea6b94f4cef349d5264c8f8bd14ac',
    'retained_actual_1918_source_parent': '08d851e39ddffdba9c09205bdf6b2fbed8d11633',
    'source_scope': 'Fresh exact 299-file import/data recovery from candidate 188b63 for five pure-data controls; not a full physical checkout or eight whole-source controls',
    'expected_tests': 5, 'process_timeout_seconds': 180, 'cleanup_grace_seconds': [3, 3],
    'expected_sources': expected,
    'recovery': {'report': pin(recovery_raw), 'all_paths_match_public_candidate_tree': True,
                 'full_source_files': 11463, 'full_source_bytes': 714015403,
                 'full_repository_physical_capture': False,
                 'historical_physical_identity_inherited': False},
}
config_raw = document(config)
(ROOT / 'INPUTS.json').write_bytes(config_raw)
old = OLD.read_text()
old_tree = ast.parse(old)
old_inputs = ast.literal_eval(next(node.value for node in old_tree.body if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'INPUTS_PIN' for t in node.targets)))
old_tuple = '("tests.test_hia_current_core_pipeline_package_domain","tests.test_hia_build_profile_current_package","tools.hia_current_core_pipeline_package_domain","tools.hia_current_core_package_domain","tools.hia_current_core_pipeline_native_profile","tools.hia_current_core_native_profile","tools.hia_build_profile_current_package","tools.hia_native_final_component_package","tools.hia_build_profile_package_relation")'
old_names = ast.literal_eval(old_tuple)
names = ('tests.test_hia_private_header_core_pipeline_package_domain', *old_names[1:],
         'tools.hia_private_header_core_pipeline_package_domain',
         'tools.hia_private_header_core_pipeline_native_profile')
old_map = {name: name.replace('.', '/') + '.py' for name in old_names}
new_map = {name: name.replace('.', '/') + '.py' for name in names}
changes = [
    ('Pipeline package pure-data controls; no installer, image, VM or Worker is invoked.',
     'Private-header pipeline package pure-data controls; no installer, image, VM or Worker is invoked.'),
    ("OUT = ROOT / 'controls-attempt-002'", "OUT = ROOT / 'controls-attempt-001'"),
    ('INPUTS_PIN = ' + json.dumps(old_inputs, separators=(',', ':')),
     'INPUTS_PIN = ' + json.dumps(pin(config_raw), separators=(',', ':'))),
    ('hepta.current-core-pipeline-package-data-controls.result.v1',
     'hepta.private-header-core-pipeline-package-data-controls.result.v1'),
    ('HIA_PIPELINE_PACKAGE_DATA_OBSERVER_SHA256',
     'HIA_PRIVATE_HEADER_PIPELINE_PACKAGE_DATA_OBSERVER_SHA256'),
    ("selector='tests.test_hia_current_core_pipeline_package_domain.CurrentCorePipelinePackageDomainDataTests'",
     "selector='tests.test_hia_private_header_core_pipeline_package_domain.PrivateHeaderCorePipelinePackageDomainDataTests'"),
    (old_tuple, '(' + ','.join(json.dumps(name) for name in names) + ')'),
    ('expected_modules=' + json.dumps(old_map, separators=(',', ':')),
     'expected_modules=' + json.dumps(new_map, separators=(',', ':'))),
]
new = old
for before, after in changes:
    assert new.count(before) == 1, before[:120]
    new = new.replace(before, after, 1)
reverse = new
for before, after in reversed(changes):
    assert reverse.count(after) == 1, after[:120]
    reverse = reverse.replace(after, before, 1)
assert reverse == old
new_tree = ast.parse(new)
old_functions = {n.name: ast.get_source_segment(old, n) for n in old_tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
new_functions = {n.name: ast.get_source_segment(new, n) for n in new_tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
assert old_functions.keys() == new_functions.keys()
unchanged = [name for name in old_functions if old_functions[name] == new_functions[name]]
assert set(unchanged) == {'pin', 'save', 'stamp', 'run', 'read_regular', 'snapshot'}
before_finally = old[old.index(' finally:\n  try:\n   after=snapshot'):]
after_finally = new[new.index(' finally:\n  try:\n   after=snapshot'):]
assert before_finally == after_finally
(ROOT / 'observe_data_controls.py').write_text(new)
(ROOT / 'review/RETAINED_OBSERVER.py').write_text(old)
(ROOT / 'review/OBSERVER.diff').write_text(''.join(difflib.unified_diff(old.splitlines(True), new.splitlines(True), fromfile='retained/observe_data_controls.py', tofile='1919/observe_data_controls.py')))
(ROOT / 'review/OBSERVER_EDITS.json').write_bytes(document([{'before': a, 'after': b} for a, b in changes]))
report = {
    'schema': 'hepta.private-header-pipeline-package-data-observer.static.v1', 'status': 'PASS',
    'scope': 'Pure-data source binding and syntax; no tests, project imports or product execution',
    'source_candidate': config['source_candidate'], 'source_tree': config['source_tree'],
    'retained_observer': pin(old.encode()), 'observer': pin(new.encode()), 'inputs': pin(config_raw),
    'source_files': len(expected), 'source_bytes': sum(row['bytes'] for row in expected.values()),
    'complete_inverse_matches': True, 'unchanged_functions': unchanged,
    'owner': pin(old_functions['run'].encode()), 'finally': pin(before_finally.encode()),
    'five_data_methods_only': True, 'expected_loaded_modules': new_map,
    'budget': {'process_seconds': 180, 'cleanup_grace_seconds': [3, 3]},
    'full_repository_physical_capture': False, 'historical_descendant_inventory_complete': False,
    'native_vm_worker_or_installer_executed': False,
}
(ROOT / 'review/OBSERVER_STATIC.json').write_bytes(document(report))
print(json.dumps({k: v for k, v in report.items() if k != 'expected_loaded_modules'}, sort_keys=True))
