"""Prepare an inert copy of the previously observed ordinary package runner.

This is source-data preparation only; it neither imports project code nor runs a
workflow. A later binding must use the actual complete prepared source snapshot.
"""
from pathlib import Path
import ast
import difflib
import hashlib
import json

ROOT = Path(__file__).resolve().parent
ORIGINAL = ROOT / 'original'
OUT = ROOT / 'unbound'
BRANCH = 'audit/hia-after-normal53-package-38b4-v1'
PINS = {
    '.github/workflows/hia-normal-package.yml': (3446, '1606155ec13c3df4b2ecb5d9a5e3be6ae387fe8a'),
    'INPUTS.json': (1439, 'be4b65928b2d8cc0f3626ce07ebedd6df2e032f4'),
    'publish_normal_package_data.py': (33265, 'bed5afa601459c18020b202bb66674f3ec5535d1'),
    'observe_normal_package.py': (8488, '20d97cf91f26339b2f1568b1143ade2b08e4fd1c'),
    'prepare_package_input.py': (2927, '575ec53a910b23a9e724831d12a449039ff96d4d'),
}


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}


def replace_assignments(source, values):
    lines = source.splitlines(keepends=True)
    tree = ast.parse(source)
    nodes = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in values:
                assert name not in nodes, ('duplicate assignment', name)
                nodes[name] = node
    assert set(nodes) == set(values), (set(nodes), set(values))
    for name, node in sorted(nodes.items(), key=lambda x: x[1].lineno, reverse=True):
        assert node.col_offset == 0
        lines[node.lineno-1:node.end_lineno] = [name+' = '+repr(values[name])+'\n']
    result = ''.join(lines)
    ast.parse(result)
    return result


def functions(source):
    lines = source.splitlines(keepends=True)
    return {node.name: ''.join(lines[node.lineno-1:node.end_lineno])
            for node in ast.parse(source).body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}


def main():
    original = {}
    for name, (size, blob) in PINS.items():
        raw = (ORIGINAL/name).read_bytes()
        actual = pin(raw)
        assert (actual['bytes'], actual['git_blob']) == (size, blob), (name, actual)
        original[name] = raw.decode('utf-8')
    candidate = dict(original)
    candidate['observe_normal_package.py'] = replace_assignments(original['observe_normal_package.py'], {'HEAD': None, 'TREE': None})
    candidate['publish_normal_package_data.py'] = replace_assignments(original['publish_normal_package_data.py'], {'INPUTS_PIN': None, 'BRANCH': BRANCH, 'SOURCE': None, 'OBSERVER': None})
    workflow = original['.github/workflows/hia-normal-package.yml']
    workflow = workflow.replace('audit/hia-current53-normal-package-38b4-v1', BRANCH)
    workflow = workflow.replace('hia-current53-normal-package-38b4-v1', 'hia-after-normal53-package-38b4-v1')
    workflow = workflow.replace('hia-current53-normal-package-${{', 'hia-after-normal53-package-${{')
    assert workflow.count('c5ba1b963bc6c0b993c4b0ed79591526fa154d94') == 1
    workflow = workflow.replace('c5ba1b963bc6c0b993c4b0ed79591526fa154d94', 'UNBOUND_ACTUAL_PREPARED_PACKAGE_INPUT')
    candidate['.github/workflows/hia-normal-package.yml'] = workflow
    binding = json.loads(original['INPUTS.json'])
    binding['branch'] = BRANCH
    binding['source'] = dict.fromkeys(('head', 'tree', 'files', 'bytes'))
    binding['observer'] = None
    binding['workflow'] = None
    candidate['INPUTS.json'] = json.dumps(binding, indent=2)+'\n'
    unchanged = {}
    for name in ('observe_normal_package.py', 'publish_normal_package_data.py', 'prepare_package_input.py'):
        before, after = functions(original[name]), functions(candidate[name])
        assert before == after, name
        unchanged[name] = {'functions_and_classes': len(before), 'all_function_text_exact': True}
    assert candidate['prepare_package_input.py'] == original['prepare_package_input.py']
    diff = ''.join(''.join(difflib.unified_diff(original[name].splitlines(True), candidate[name].splitlines(True), fromfile='original/'+name, tofile='unbound/'+name)) for name in sorted(candidate))
    for name, source in candidate.items():
        destination = OUT/name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(source)
    (ROOT/'UNBOUND.diff').write_text(diff)
    review = {
        'schema': 'hepta.normal-package-unbound-source-review.v1',
        'original_runner': '487d5e2da2320fa6c4cb1378e6677737e58e540d',
        'original_run_id': 49633842651,
        'original_job_id': 152861976504,
        'intended_branch': BRANCH,
        'original_files': {name: pin(source.encode()) for name, source in original.items()},
        'candidate_files': {name: pin(source.encode()) for name, source in candidate.items()},
        'function_text_checks': unchanged,
        'preflight_whole_file_exact': True,
        'product_input_bound': False,
        'workflow_activated': False,
        'product_executed': False,
        'budgets_and_original_controls_unchanged': True,
        'python_and_dependency_pins_unchanged': True,
        'diff': pin(diff.encode()),
    }
    (ROOT/'UNBOUND_REVIEW.json').write_text(json.dumps(review, indent=2, sort_keys=True)+'\n')
    print(json.dumps({'files': len(candidate), 'function_text_checks': unchanged, 'diff': review['diff'], 'workflow_activated': False, 'product_executed': False}, sort_keys=True))


if __name__ == '__main__':
    main()
