"""Data-only independent review of the failed and successful Store components."""
import ast
import collections
import hashlib
import json
import pathlib
import re
import tarfile

B = pathlib.Path('/tmp/hia-root-Store-worker-originals-96e358')
F = pathlib.Path('/tmp/hia-backend-F4-store-worker-fix-96e358')
def digest(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
def decode(raw):
    def pairs(rows):
        out = {}
        for k, v in rows:
            assert k not in out
            out[k] = v
        return out
    return json.loads(raw, object_pairs_hook=pairs)
def pin(raw, row):
    assert digest(raw) == {k: row[k] for k in ('bytes', 'sha256')}
def owner(row):
    assert row['complete'] and row['observed_echild']
    assert all(row[k] == [] for k in ('errors', 'live_children_killed', 'remaining_direct_children', 'interrupted_signals'))
    assert not row['external_operator_unit_cleanup_required']

raw_archive = (B / 'ORIGINALS.tar.xz').read_bytes()
assert digest(raw_archive) == {'bytes': 1121300, 'sha256': 'fe09fb9f76f490fe177b4925cd3af16b9de257732ecea20ebc75b333583337ad'}
with tarfile.open(B / 'ORIGINALS.tar.xz', 'r:xz') as tf:
    mm = tf.getmembers()
    assert len(mm) == len({m.name for m in mm}) == 37 and all(m.isfile() for m in mm)
    assert all(not pathlib.PurePosixPath(m.name).is_absolute() and '..' not in pathlib.PurePosixPath(m.name).parts for m in mm)
    files = {m.name: tf.extractfile(m).read() for m in mm}
manifest = decode(files.pop('ORIGINALS-MANIFEST.json'))
assert len(manifest) == 36 and {m['path'] for m in manifest} == set(files)
for entry in manifest:
    pin(files[entry['path']], entry)
    assert (B / 'original-36' / entry['path']).read_bytes() == files[entry['path']]
assert sum(len(raw) for raw in files.values()) == 28955211

base_raw = pathlib.Path('/tmp/hia-root-F4-publication-review-96e358/INPUTS.reconstructed.json').read_bytes()
base = decode(base_raw)
before = (F / 'test_hia_agent_store_runtime.before.py').read_bytes()
after = files['fixture/test_hia_agent_store_runtime.py']
assert after == (F / 'test_hia_agent_store_runtime.after.py').read_bytes()
assert hashlib.sha256(before).hexdigest() == '2735e0e47d8da777655db5b152bead3e2e4271b181abf1fb7cfc581aa693282c'
assert hashlib.sha256(after).hexdigest() == 'b42e9d16c3f9bad68024451948e8b3bc25a6ad4febbdccfcccb9f58f800dc6d1'
def methods(raw):
    return {(c.name, f.name): f for c in ast.parse(raw).body if isinstance(c, ast.ClassDef)
            for f in c.body if isinstance(f, ast.FunctionDef) and f.name.startswith('test_')}
old_methods, new_methods = methods(before), methods(after)
assert len(old_methods) == 9 and len(new_methods) == 10 and set(old_methods) <= set(new_methods)
def assertions(node):
    return collections.Counter(ast.dump(x, include_attributes=False) for x in ast.walk(node)
        if isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute)
        and isinstance(x.func.value, ast.Name) and x.func.value.id == 'self'
        and x.func.attr.startswith('assert'))
assert sum(sum(assertions(m).values()) for m in old_methods.values()) == 77
for key, value in old_methods.items():
    assert assertions(value) == assertions(new_methods[key])
unchanged = sum(ast.dump(v) == ast.dump(new_methods[k]) for k, v in old_methods.items())
assert unchanged == 7
results = {}
for version in ('v1', 'v2'):
    r = decode(files[version + '/RESULT.json'])
    results[version] = r
    assert files[version + '/BASE-BEFORE.json'] == files[version + '/BASE-AFTER.json'] == base_raw
    assert files[version + '/FIXTURE-BEFORE.json'] == files[version + '/FIXTURE-AFTER.json']
    fixture = decode(files[version + '/FIXTURE-BEFORE.json'])['source_files']
    assert len(fixture) == len(base['files']) == 9324
    assert [a['path'] for a, b in zip(base['files'], fixture) if a != b] == ['tests/test_hia_agent_store_runtime.py']
    assert sum(a['bytes'] for a in fixture) == 600294000
    assert files[version + '/PRODUCTS-BEFORE.json'] == files[version + '/PRODUCTS-AFTER.json']
    products = decode(files[version + '/PRODUCTS-BEFORE.json'])
    assert len(products) == len({x['path'] for x in products}) == 137
    assert sum(x['bytes'] for x in products) == 92061459
    for key, name in (('base_before', 'BASE-BEFORE.json'), ('base_after', 'BASE-AFTER.json'),
                      ('fixture_before', 'FIXTURE-BEFORE.json'), ('fixture_after', 'FIXTURE-AFTER.json'),
                      ('products_before', 'PRODUCTS-BEFORE.json'), ('products_after', 'PRODUCTS-AFTER.json')):
        pin(files[version + '/' + name], r[key])
    assert r['operator_component_limit_seconds'] == 300 and r['elapsed_seconds'] < 300
    assert not r['original_F4_result_replaced'] and not r['original_step_budget_changed']
    owner(r['phase']['process_ownership'])
    owner(r['terminal_process_ownership'])
    owner(r['terminal_process_ownership_after_source_seal'])
    assert files[version + '/OPERATOR.py'] == (F / ('STORE-COMPONENT-' + version + '.py')).read_bytes()
assert files['v1/PRODUCTS-BEFORE.json'] == files['v2/PRODUCTS-BEFORE.json']
assert files['v1/FIXTURE-BEFORE.json'] == files['v2/FIXTURE-BEFORE.json']
v1, v2 = results['v1'], results['v2']
assert not v1['passed'] and v1['phase']['exit_code'] == 1
assert 'timed out after 15 seconds' in files['v1/stderr.log'].decode()
assert 'Ran 10 tests in 122.188s' in files['v1/stderr.log'].decode()
assert 'FAILED (errors=1)' in files['v1/stderr.log'].decode()
assert v2['passed'] and v2['phase']['exit_code'] == 0 and not v2['phase']['timed_out']
log = files['v2/stderr.log'].decode()
rows = re.findall(r'^(test_\S+ \([^\n]+\)) \.\.\. ok$', log, re.M)
assert len(rows) == len(set(rows)) == 10 and rows == v2['test_methods']
assert log.endswith('Ran 10 tests in 77.455s\n\nOK\n')
authority = decode(decode((F / 'ROOT-COMPONENT-v2-AUTHORITATIVE-STATUS.json').read_bytes())['content'][0]['text'])
assert authority['job_id'] == '1a257c9ab13-e37d-1e73f' and authority['state'] == 'succeeded'
assert authority['exit_code'] == 0 and not authority['timed_out']
assert all(authority[k] for k in ('output_complete', 'output_durable', 'terminal_publication_confirmed'))

trace = decode(files['trace/RESULT.json'])
assert trace['diagnostic_only'] and trace['diagnostic_complete']
assert trace['product_call_passed'] and not trace['product_qualification']
assert trace['original_subprocess_timeout_seconds'] == 15 and trace['call_elapsed_seconds'] < 15
assert trace['returncode'] == 0 and not trace['call_timed_out']
for key in ('call_owner', 'terminal_owner', 'terminal_owner_after_seal'):
    owner(trace[key])
for item in trace['files']:
    pin(files['trace/' + item['path']], item)
trace_raw = files['trace/syscalls.log']
analysis = decode(files['trace/SYSCALL-ANALYSIS-v1.json'])
assert len(trace_raw) == analysis['trace_bytes'] == 6441259
assert hashlib.sha256(trace_raw).hexdigest() == analysis['trace_sha256']
trace_text = trace_raw.decode()
assert len(trace_text.splitlines()) == analysis['lines'] == 40593
execs = collections.Counter(re.findall(r'execve\("([^\"]+)"', trace_text))
assert sum(execs.values()) == 62
assert not any(re.search(r'/(?:clang(?:-\d+)?|gcc|cargo)$', name) for name in execs)
worker_report = decode(files['trace/stdout.log'])
assert worker_report['complete'] is True and worker_report['response']['status'] == 'completed'
assert not files['trace/stderr.log']

review = {
    'schema': 'hepta.audit.Store.worker.root.complete-evidence-review.v1',
    'root_review_passed': True, 'data_only_review': True, 'archive': digest(raw_archive),
    'archive_members': 37, 'declared_complete_files': 36, 'declared_file_bytes': 28955211,
    'all_36_complete_sha256_checked': True, 'original_source': base['head'], 'source_files': 9324,
    'base_maps_match_independent_whole_F4_map': True, 'fixture_delta_files': ['tests/test_hia_agent_store_runtime.py'],
    'fixture_before_after_and_v1_v2_equal': True, 'reused_products': 137, 'reused_product_bytes': 92061459,
    'all_product_maps_before_after_and_v1_v2_equal': True,
    'original_methods_preserved': 9, 'original_assertion_ASTs_preserved': 77, 'unchanged_original_method_ASTs': 7,
    'new_actual_method': 'InstalledAgentStore.test_public_worker_rejects_ambient_native_selection',
    'v1': {'passed': False, 'actual_methods': 10, 'passed_methods': 9, 'errors': 1, 'failure': 'original 15-second worker call timeout', 'result': digest(files['v1/RESULT.json'])},
    'v2': {'passed': True, 'actual_unique_methods': 10, 'skipped': 0, 'unittest_seconds': 77.455, 'component_seconds': v2['elapsed_seconds'], 'new_diagnostic_cap_seconds': 300, 'result': digest(files['v2/RESULT.json'])},
    'owners_each_component': 3, 'all_component_owners_ECHILD_no_livekill': True,
    'trace': {'diagnostic_only': True, 'call_seconds': trace['call_elapsed_seconds'], 'complete_trace': digest(trace_raw), 'lines': 40593, 'exec_count': 62, 'exec_paths': dict(execs), 'clang_gcc_cargo_exec_observed': False},
    'prior_timeout_cause_established': False, 'universal_latency_stability_established': False,
    'whole_native18_qualified': False, 'old_failure_rewritten': False,
    'file_custody_scope': 'Complete per-read byte and metadata checks plus before/after source/product snapshots. No claim of continuous inode identity throughout the job.',
    'download_read_error_preserved': 'One SSH255 read at offset589824; same immutable file version reread only, no product rerun.',
}
dest = B / 'ROOT-COMPLETE-REVIEW.json'
raw = (json.dumps(review, sort_keys=True, indent=2) + '\n').encode()
assert not dest.exists() or dest.read_bytes() == raw
dest.write_bytes(raw)
print(json.dumps({'passed': True, 'review': str(dest), **digest(raw)}, sort_keys=True))
