"""Independent data-only review; imports no candidate author or test module."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).parent
SOURCE = Path('/tmp/u16-native-derivation-readback-a0c846c577cc/source-git-tree.json')
TARGET = 'tests/test_hia_cold_construction_front.py'


def pins(data):
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()}


def tree_sha(entries):
    root = {}
    for e in entries:
        node = root
        parts = e['path'].split('/')
        for p in parts[:-1]:
            node = node.setdefault(p, {})
        assert parts[-1] not in node
        node[parts[-1]] = (e['mode'], e['sha'])

    def digest(node):
        rows = []
        for name, value in node.items():
            directory = isinstance(value, dict)
            mode, sha = ('40000', digest(value)) if directory else value
            rows.append((name.encode() + (b'/' if directory else b''),
                         mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(sha)))
        body = b''.join(row for _, row in sorted(rows))
        return hashlib.sha1(b'tree ' + str(len(body)).encode() + b'\0' + body).hexdigest()
    return digest(root)


handoff = json.loads((ROOT / 'handoff.json').read_text())
before = (ROOT / 'before' / TARGET).read_bytes()
after = (ROOT / 'after' / TARGET).read_bytes()
assert pins(before) == handoff['before']
assert pins(after) == handoff['after']
inverse = json.loads((ROOT / 'exact-inverse.json').read_text())
forward, backward = before, after
for edit in sorted(inverse['edits'], key=lambda x: x['before_offset'], reverse=True):
    at = edit['before_offset']; old = edit['before_text'].encode(); new = edit['after_text'].encode()
    assert forward[at:at + len(old)] == old
    forward = forward[:at] + new + forward[at + len(old):]
for edit in sorted(inverse['edits'], key=lambda x: x['after_offset'], reverse=True):
    at = edit['after_offset']; old = edit['before_text'].encode(); new = edit['after_text'].encode()
    assert backward[at:at + len(new)] == new
    backward = backward[:at] + old + backward[at + len(new):]
assert forward == after and backward == before


def methods(data):
    text = data.decode()
    parsed = ast.parse(text)
    return {n.name: ast.get_source_segment(text, n) for c in parsed.body if isinstance(c, ast.ClassDef)
            for n in c.body if isinstance(n, ast.FunctionDef)}


old_methods, new_methods = methods(before), methods(after)
assert old_methods.keys() <= new_methods.keys()
changed_methods = [k for k in old_methods if old_methods[k] != new_methods[k]]
assert changed_methods == ['test_each_extra_emission_uses_the_same_current_projected_wire']
added_tests = [k for k in new_methods if k not in old_methods and k.startswith('test_')]
assert len(added_tests) == 2
original_second = (ROOT / 'before/tests/test_hia_cold_qualification_helpers.py').read_bytes()
assert original_second == (ROOT / 'after/tests/test_hia_cold_qualification_helpers.py').read_bytes()
original_test_count = sum(k.startswith('test_') for k in old_methods) + sum(k.startswith('test_') for k in methods(original_second))
assert original_test_count == 11

tree = json.loads(SOURCE.read_text())
assert tree['sha'] == '3cb3819ecf0c6a6255078c6a1a0b5e3f1ce6805c' and not tree['truncated']
leaves = [e for e in tree['tree'] if e['type'] != 'tree']
assert len(leaves) == 8595 and sum(e['size'] for e in leaves) == 563223755
assert tree_sha(leaves) == tree['sha']
by_path = {e['path']: e for e in leaves}
baseline = json.loads((ROOT / 'baseline-inputs.json').read_text())
assert len(baseline) == 11
for path, expected in baseline.items():
    assert pins((ROOT / 'before' / path).read_bytes()) == expected
    assert by_path[path]['sha'] == expected['git_blob']
    assert by_path[path]['size'] == expected['bytes']

observations = {}
for case, count, exit_code in [('before', 11, 1), ('after', 13, 0)]:
    report = json.loads((ROOT / (case + '-run/report.json')).read_text())
    audit = json.loads((ROOT / (case + '-run/audit.json')).read_text())
    assert report['source_inputs_before'] == report['source_inputs_after']
    assert len(report['source_inputs_before']) == 11
    for path, expected in report['source_inputs_before'].items():
        assert len(expected['identity']) == 8
        actual = pins((ROOT / case / path).read_bytes())
        assert actual == {k: expected[k] for k in actual}
        assert actual == (handoff['after'] if case == 'after' and path == TARGET else baseline[path])
    for stream, expected in report['full_streams'].items():
        actual = pins((ROOT / (case + '-run') / stream).read_bytes())
        assert {k: actual[k] for k in expected} == expected
    stderr = (ROOT / (case + '-run/stderr.bin')).read_text()
    assert 'Ran %d tests' % count in stderr
    assert ('FAILED (errors=1)' in stderr and 'KeyError:' in stderr) if case == 'before' else stderr.rstrip().endswith('OK')
    assert report['returncode'] == exit_code
    assert report['observer_limit_seconds'] == 60 and report['elapsed_ns'] < 60_000_000_000
    assert report['original_workflow_step_timeout_override'] is None
    assert not audit['blocked_events'] and not audit['native_or_subprocess_execution_requested']
    assert report['argv'][-2:] == ['tests.test_hia_cold_construction_front', 'tests.test_hia_cold_qualification_helpers']
    observations[case] = {'tests': count, 'returncode': exit_code, 'elapsed_ns': report['elapsed_ns'],
                          'source_files': 11, 'complete_bytes_and_eight_stat_fields_unchanged': True,
                          'full_streams': report['full_streams'], 'observer_limit_seconds': 60}

new_leaves = [dict(e, sha=handoff['after']['git_blob'], size=len(after)) if e['path'] == TARGET else dict(e)
              for e in leaves]
report = {'schema': 'hepta.fu17.source-test.root-review.v1',
          'parent_commit': 'f407afdc6c19bc08ad8d87441ebac761e1fffa55',
          'parent_tree': tree['sha'], 'expected_tree': tree_sha(new_leaves),
          'source_files': len(new_leaves), 'source_bytes': sum(e['size'] for e in new_leaves),
          'changed_paths': [TARGET], 'candidate': pins(after), 'original': pins(before),
          'full_forward_and_inverse_verified': True, 'original_tests_retained': original_test_count,
          'changed_original_methods': changed_methods, 'added_tests': added_tests,
          'observations': observations, 'native_sources_or_images_changed': False,
          'remote_original_same_domain_gate_passed': False, 'whole_cold_qualified': False,
          'whole_native_delivery_qualified': False, 'production_authority_changed': False}
(ROOT / 'root-review.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
print(json.dumps(report, indent=2))
