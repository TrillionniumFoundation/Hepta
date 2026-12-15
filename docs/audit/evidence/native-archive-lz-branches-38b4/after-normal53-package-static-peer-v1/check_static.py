"""Pure data peer review: parse source text only; never import project code."""
import ast
import hashlib
import json
from pathlib import Path

BASE = Path('/workspace/scratch/38b49c2e4241/normal-after-prepare-candidate-001')
OUT = Path(__file__).parent

def pin(data):
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()}

def functions(text):
    lines = text.splitlines(keepends=True)
    return [(n.name, ''.join(lines[min([n.lineno] + [d.lineno for d in n.decorator_list])-1:n.end_lineno]))
            for n in ast.walk(ast.parse(text)) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]

def assignments(text):
    return {n.targets[0].id: n for n in ast.parse(text).body
            if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)}

report = {'schema': 'hepta.normal-after-prepare-independent-static-peer.v1',
          'reviewer': 'native_continuation', 'status': 'STATIC_PEER_GO',
          'source_head': 'eef512b1173168e3dac589ffc03b816ce419d3df',
          'source_tree': '0591696d1114d0eb275c7137e6e144d52d2f44fc',
          'runner_head': '0c59dbecc694cd06379a1994feaf98b13fc2e77d',
          'actual_normal_source_origin_run': 49641799235,
          'actual_normal_source_origin_job': 152890420155,
          'files': {}, 'python_checks': {}}
expected = json.loads((BASE / 'BOUND_REVIEW.json').read_text())['files']
allowed = {'observe_normal_package.py': {'HEAD', 'TREE'},
           'prepare_package_input.py': set(),
           'publish_normal_package_data.py': {'INPUTS_PIN', 'BRANCH', 'SOURCE', 'OBSERVER'}}
for name, permitted in allowed.items():
    before = (BASE / 'original' / name).read_bytes()
    after = (BASE / 'bound' / name).read_bytes()
    b, a = before.decode(), after.decode()
    bf, af = functions(b), functions(a)
    assert bf == af, name
    ba, aa = assignments(b), assignments(a)
    assert ba.keys() == aa.keys(), name
    changed = {k for k in ba if ast.dump(ba[k], include_attributes=False) != ast.dump(aa[k], include_attributes=False)}
    assert changed == permitted, (name, changed)
    bl, al = b.splitlines(keepends=True), a.splitlines(keepends=True)
    for key in sorted(permitted, key=lambda k: aa[k].lineno, reverse=True):
        al[aa[key].lineno-1:aa[key].end_lineno] = bl[ba[key].lineno-1:ba[key].end_lineno]
    assert ''.join(al).encode() == before, name
    report['python_checks'][name] = {'functions_including_nested': len(bf),
                                     'top_level_functions': sum(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) for n in ast.parse(b).body),
                                     'all_function_bytes_equal': True,
                                     'allowed_assignments_only': sorted(changed), 'whole_file_inverse_equal': True}

old_workflow = (BASE / 'original/.github/workflows/hia-normal-package.yml').read_bytes()
new_workflow = (BASE / 'bound/.github/workflows/hia-normal-package.yml').read_bytes()
assert old_workflow.count(b'current53') == 3
assert old_workflow.count(b'c5ba1b963bc6c0b993c4b0ed79591526fa154d94') == 1
assert new_workflow == old_workflow.replace(b'current53-normal-package', b'after-normal53-package').replace(
    b'c5ba1b963bc6c0b993c4b0ed79591526fa154d94', b'eef512b1173168e3dac589ffc03b816ce419d3df')
assert b'${{ runner.temp }}' not in new_workflow
assert b'"$RUNNER_TEMP" "$GITHUB_RUN_ID" "$GITHUB_RUN_ATTEMPT" >> "$GITHUB_ENV"' in new_workflow

old_inputs = json.loads((BASE / 'original/INPUTS.json').read_bytes())
new_inputs = json.loads((BASE / 'bound/INPUTS.json').read_bytes())
diff_paths = []
def compare(a, b, path=()):
    assert type(a) is type(b), path
    if isinstance(a, dict):
        assert a.keys() == b.keys(), path
        for key in a: compare(a[key], b[key], path+(key,))
    elif a != b:
        diff_paths.append('.'.join(path))
compare(old_inputs, new_inputs)
assert set(diff_paths) == {'branch', 'source.head', 'source.tree', 'observer.sha256', 'observer.git_blob',
                           'workflow.bytes', 'workflow.sha256', 'workflow.git_blob'}
assert new_inputs['source'] == {'head': report['source_head'], 'tree': report['source_tree'],
                                'files': 11342, 'bytes': 709247002}
for name, claimed in expected.items():
    actual = pin((BASE / 'bound' / name).read_bytes())
    assert actual == claimed, (name, actual, claimed)
    report['files'][name] = actual
assert new_inputs['observer'] == report['files']['observe_normal_package.py']
assert new_inputs['preflight'] == report['files']['prepare_package_input.py']
assert new_inputs['workflow'] == report['files']['.github/workflows/hia-normal-package.yml']
pub_assign = assignments((BASE / 'bound/publish_normal_package_data.py').read_text())
assert ast.literal_eval(pub_assign['INPUTS_PIN'].value) == report['files']['INPUTS.json']
assert ast.literal_eval(pub_assign['SOURCE'].value) == new_inputs['source']
assert ast.literal_eval(pub_assign['OBSERVER'].value) == new_inputs['observer']
assert ast.literal_eval(pub_assign['BRANCH'].value) == new_inputs['branch']
report.update({'total_top_level_function_count': sum(v['top_level_functions'] for v in report['python_checks'].values()),
               'total_function_count_including_nested': sum(v['functions_including_nested'] for v in report['python_checks'].values()),
               'workflow_complete_inverse_equal': True,
               'inputs_changed_paths': sorted(diff_paths),
               'original_180_3_3_and_eight_controls_retained_by_complete_function_bytes': True,
               'workflow_environment_context_fix_retained': True,
               'product_or_observer_executed_by_peer': False,
               'native_qualification_granted': False,
               'checks_limited_to_local_bound_and_fixed_original_bytes': True})
assert report['total_top_level_function_count'] == 27
assert report['total_function_count_including_nested'] == 36
data = (json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + '\n').encode()
(OUT / 'PEER_REVIEW.json').write_bytes(data)
print(json.dumps({'status': report['status'], 'top_level_functions': report['total_top_level_function_count'],
                  'including_nested_functions': report['total_function_count_including_nested'],
                  'report': pin(data), 'checker': pin(Path(__file__).read_bytes())}))
