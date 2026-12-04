"""Independent data review of the concrete policy predecessor source change."""
import ast
import base64
import hashlib
import json
import pathlib
import struct
import zlib

ROOT = pathlib.Path(__file__).resolve().parent


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def constant(tree, name):
    return next(n for n in tree.body if isinstance(n, ast.Assign) and
                any(isinstance(t, ast.Name) and t.id == name for t in n.targets))


before = (ROOT / 'before/tools/generate_hia_cold_toolchain_build.py').read_bytes()
after = (ROOT / 'source/tools/generate_hia_cold_toolchain_build.py').read_bytes()
assert pin(before)['git_blob'] == 'c3df44a2d3cab50bdb23c586ec7ee2b1000e33ac'
assert pin(after)['git_blob'] == '4a2636650a3ecebb18883bc1e6c5809c762aa77c'
old_ast, new_ast = ast.parse(before), ast.parse(after)
old_history = ast.literal_eval(constant(old_ast, 'FRONTEND_SOURCE_HISTORY').value)
new_history_node = constant(new_ast, 'FRONTEND_SOURCE_HISTORY')
new_history = ast.literal_eval(new_history_node.value)
assert set(new_history) - set(old_history) == {'core_edit/publication_policy'}
assert all(new_history[k] == old_history[k] for k in old_history)
for i, k in enumerate(new_history_node.value.keys):
    if ast.literal_eval(k) == 'core_edit/publication_policy':
        del new_history_node.value.keys[i]
        del new_history_node.value.values[i]
        break
assert ast.dump(new_ast, include_attributes=False) == ast.dump(old_ast, include_attributes=False)
row = new_history['core_edit/publication_policy']
current = (ROOT / 'source/examples/hia_bootstrap/core_edit/publication_policy.hepta').read_bytes()
historical = (ROOT / 'before/examples/hia_bootstrap/core_edit/publication_policy.hepta').read_bytes()
function = zlib.decompress(base64.b64decode(row['historical_function_zlib_base64'], validate=True))
assert (len(current), hashlib.sha256(current).hexdigest()) == (row['current_bytes'], row['current_sha256'])
assert (len(historical), hashlib.sha256(historical).hexdigest()) == (row['historical_bytes'], row['historical_sha256'])
assert (len(function), hashlib.sha256(function).hexdigest()) == (row['historical_function_bytes'], row['historical_function_sha256'])
offset, size = row['offset'], row['current_function_bytes']
assert (offset, size) == (71, 47410)
current_function = current[offset:offset + size]
assert hashlib.sha256(current_function).hexdigest() == row['current_function_sha256']
assert current[:offset] + function + current[offset + size:] == historical
assert historical[:offset] + current_function + historical[offset + len(function):] == current
old_test_raw = (ROOT / 'before/tests/test_hia_cold_construction_front.py').read_bytes()
new_test_raw = (ROOT / 'source/tests/test_hia_cold_construction_front.py').read_bytes()
old_test, new_test = ast.parse(old_test_raw), ast.parse(new_test_raw)
old_methods = {n.name: n for n in ast.walk(old_test) if isinstance(n, ast.FunctionDef) and n.name.startswith('test_')}
new_methods = {n.name: n for n in ast.walk(new_test) if isinstance(n, ast.FunctionDef) and n.name.startswith('test_')}
assert len(old_methods) == 7 and len(new_methods) == 10
assert all(ast.dump(n, include_attributes=False) == ast.dump(new_methods[name], include_attributes=False) for name, n in old_methods.items())
old_pins = ast.literal_eval(constant(old_test, 'HISTORICAL_FRONTENDS').value)
new_pins = ast.literal_eval(constant(new_test, 'HISTORICAL_FRONTENDS').value)
assert all(new_pins[k] == old_pins[k] for k in old_pins)
assert new_pins['core_edit/publication_policy'] == (len(current), pin(current)['sha256'], len(historical), pin(historical)['sha256'], offset, size)
controls = json.loads((ROOT / 'source-controls-v1/report.json').read_bytes())
for key, code in (('missing-history-counterexample', 1), ('original-seven-plus-three-controls', 0)):
    actual = controls['results'][key]
    assert actual['returncode'] == actual['supervisor_returncode'] == code
    assert actual['qualification_seconds'] == 60 and actual['cleanup_seconds'] == 3
    assert not actual['timed_out'] and actual['exit_observed_before_deadline']
    c = actual['cleanup']
    assert c['complete'] and c['leader_reaped'] and c['observed_echild'] and not c['errors'] and not c['remaining_direct_children']
    assert not c['deadline_exceeded'] and c['elapsed_ns'] <= 3000000000
    for name, expected in actual['streams'].items():
        assert pin((ROOT / 'source-controls-v1' / key / name).read_bytes()) == expected
plans = {}
for label in ('before', 'after'):
    raw = (ROOT / 'source-controls-v1' / (label + '-semantic-roots.hiacases')).read_bytes()
    assert pin(raw) == controls[label + '_plan']
    magic, n, zero1, zero2 = struct.unpack_from('<8s3Q', raw)
    assert magic == b'HIAQPL01' and zero1 == zero2 == 0
    pos, calls, comparisons = 32, [], []
    for sequence in range(n):
        op, ident, argc, payload_length = struct.unpack_from('<4Q', raw, pos)
        pos += 32
        args = struct.unpack_from('<' + 'Q' * argc, raw, pos)
        pos += 8 * argc
        payload = raw[pos:pos + payload_length]
        pos += payload_length
        assert len(payload) == payload_length
        if op == 5:
            assert args[2] == 20
            calls.append({'sequence': sequence, 'seconds': args[2]})
        if op == 6:
            comparisons.append({'sequence': sequence, 'different': args[2]})
    assert pos == len(raw)
    plans[label] = {'plan': pin(raw), 'nodes': n, 'all_calls_seconds_20': True, 'call_count': len(calls), 'compare_count': len(comparisons)}
assert plans['before']['plan']['git_blob'] == 'c2153e989bd3b5342975ab9c820ff0b2ac346903'
assert plans['after']['plan']['git_blob'] == 'd29dc6c62164e2a22aa4296cfc437cdf08cd29f6'
result = {'schema': 'hia.policy-predecessor.root-source-review.v1',
          'generator_before': pin(before), 'generator_after': pin(after),
          'only_generator_AST_delta_one_source_history_row': True,
          'current_policy': pin(current), 'historical_policy': pin(historical),
          'complete_forward_inverse_source_bytes_equal': True,
          'original_seven_test_methods_AST_exact': True,
          'original_two_independent_source_pin_tuples_exact': True,
          'three_added_controls': sorted(set(new_methods) - set(old_methods)),
          'actual_control_receipts_and_all_streams_read': True,
          'old_missing_history_control_reproduces_failure': True,
          'candidate_original_seven_plus_three_pass': True,
          'plan_data_review': plans,
          'tests_before': pin(old_test_raw), 'tests_after': pin(new_test_raw),
          'native_artifacts_executed_by_reader': False,
          'actual_source_authoring_complete': False, 'cold_qualified': False, 'installation_qualified': False,
          'next_required': 'Original native preparation regenerates every affected source before a successor freeze and original same-budget gate.'}
(ROOT / 'root-source-review.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
