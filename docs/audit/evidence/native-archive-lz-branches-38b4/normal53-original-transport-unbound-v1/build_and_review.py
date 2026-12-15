"""Assemble literal source and check AST/bytes only; do not run either reader."""
from pathlib import Path
import ast
import difflib
import hashlib
import json

ROOT = Path(__file__).resolve().parent
ORIGINAL = Path('/workspace/scratch/38b49c2e4241/native-continuation-001/normal53-original-data-unbound-001/read_normal53_original.py')
HELPER = Path('/workspace/scratch/38b49c2e4241/runtime-38b4/normal-package-publisher-draft-v1/publish_blob_original.py')


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def body(raw, node):
    return b''.join(raw.splitlines(keepends=True)[node.lineno - 1:node.end_lineno])


original, helper = ORIGINAL.read_bytes(), HELPER.read_bytes()
tail = b"if __name__ == '__main__':\n    main()\n"
assert original.endswith(tail)
embedded = original[:-len(tail)].replace(b'def main():', b'def read_original_main():', 1)
source = (ROOT / 'prefix.py.txt').read_bytes() + embedded + (ROOT / 'suffix.py.txt').read_bytes().replace(
    b'# PINNED PUBLISH_BLOB INSERTION', helper.rstrip(b'\n'))
tree, old_tree = ast.parse(source), ast.parse(original)
begin, end = b'# BEGIN PINNED ORIGINAL READER\n', b'# END PINNED ORIGINAL READER\n'
assert source.count(begin) == source.count(end) == 1
inverse = source.split(begin, 1)[1].split(end, 1)[0].replace(b'def read_original_main():', b'def main():', 1) + tail
assert inverse == original
inputs_raw = (ROOT / 'INPUTS.template.json').read_bytes()
inputs = json.loads(inputs_raw)
assert pin(original) == inputs['reader_template'] == {
    'bytes': 18671, 'sha256': 'd46a79149ae530ea0f009029d09987e19cc36d69e3e67a7bff67902653048c3e',
    'git_blob': '5774699d65c4599bb428e6195e5029bdd229ff24'}
functions = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}
old_functions = [node for node in old_tree.body if isinstance(node, ast.FunctionDef)]
assert len(old_functions) == 7
preserved = []
for node in old_functions:
    name = 'read_original_main' if node.name == 'main' else node.name
    before, after = body(original, node), body(source, functions[name])
    expected = before.replace(b'def main():', b'def read_original_main():', 1) if node.name == 'main' else before
    assert after == expected
    preserved.append({'original_name': node.name, 'embedded_name': name, 'before': pin(before),
                      'after': pin(after), 'complete_body_preserved': True})
helper_node = next(node for node in ast.parse(helper).body if isinstance(node, ast.FunctionDef))
assert body(helper, helper_node) == body(source, functions['publish_blob'])
none_constants = set()
for node in tree.body:
    if isinstance(node, ast.Assign) and len(node.targets) == 1:
        if isinstance(node.targets[0], ast.Name) and isinstance(node.value, ast.Constant) and node.value.value is None:
            none_constants.add(node.targets[0].id)
        elif isinstance(node.targets[0], ast.Tuple) and isinstance(node.value, ast.Tuple):
            for target, value in zip(node.targets[0].elts, node.value.elts):
                if isinstance(value, ast.Constant) and value.value is None:
                    none_constants.add(target.id)
required_none = {'INPUTS_PIN', 'RUN', 'JOB', 'HEAD', 'TREE', 'RUNNER', 'RUNNER_TREE',
                 'OBSERVER_SHA', 'OBSERVER_BLOB', 'OBSERVER_BYTES', 'COUNT', 'TOTAL', 'DATA_TOKEN'}
assert required_none <= none_constants
allowed_imports = {'base64', 'contextlib', 'os', 'sys', 'urllib', 'pathlib', 'argparse', 'ast',
                   'binascii', 'gzip', 'hashlib', 'io', 'json', 'stat', 'struct', 'traceback', 'zipfile'}
imports = []
for node in ast.walk(tree):
    if isinstance(node, ast.Import):
        imports.extend(alias.name for alias in node.names)
    elif isinstance(node, ast.ImportFrom):
        assert node.level == 0
        imports.append(node.module)
    elif isinstance(node, ast.Call):
        if isinstance(node.func, ast.Name):
            assert node.func.id not in {'eval', 'exec', 'compile', '__import__'}
        if isinstance(node.func, ast.Attribute):
            assert node.func.attr not in {'Popen', 'system', 'fork', 'spawn', 'execv', 'execve', 'posix_spawn'}
assert {name.split('.')[0] for name in imports} <= allowed_imports
entry = functions['transport_main']
assert isinstance(entry.body[0], ast.Global)
first = entry.body[1]
assert isinstance(first, ast.Expr) and isinstance(first.value, ast.Call) and first.value.func.id == 'require'
assert ast.dump(first.value.args[0], include_attributes=False) == ast.dump(
    ast.parse('INPUTS_PIN is not None', mode='eval').body, include_attributes=False)
assert b'/git/refs' not in source
prior = (ROOT / 'transport_normal53_original.v1-08e2.py.txt').read_bytes()
diff = ''.join(difflib.unified_diff(prior.decode().splitlines(True), source.decode().splitlines(True),
                                  fromfile='unexecuted-v1-08e2', tofile='unbound-v2')).encode()
report = {'schema': 'hepta.audit.normal53-transport-unbound-static.v1', 'status': 'STATIC_PASS',
    'reader': pin(source), 'inputs_template': pin(inputs_raw), 'original_reader': pin(original),
    'original_reader_complete_inverse': True, 'original_functions': preserved,
    'publisher_function': pin(body(source, functions['publish_blob'])),
    'approved_publish_blob_function_exact': True, 'top_level_unbound_constants': sorted(required_none),
    'imports': sorted(set(imports)), 'only_standard_library_imports': True,
    'unbound_refusal_precedes_output_token_network': True, 'prior_unexecuted_draft': pin(prior),
    'peer_fix_diff': pin(diff), 'peer_fixes': [
        'Artifact Git SHA is optional; metadata bytes/SHA256 are mandatory and observed Git is exported.',
        'Finally preserves every received ZIP even if bound identity differs; no qualification follows.',
        'Prepared-source permission additionally requires original run and job success.',
        'Published READBACK bytes/stat must match the report already used for decisions.'],
    'actual_reader_executed': False, 'network_transport_executed': False, 'project_imported': False,
    'native_executed': False, 'workflow_activated': False,
    'known_original_run_not_yet_bound': 49641799235, 'known_original_job_not_yet_bound': 152890420155,
    'artifact_id_known': False,
    'scope': 'Static source/AST/inverse checks only. No original run success or future readback is inferred.',
    'legacy_two_part_consumer': 'Unmodified. ZIP >12MiB needs separate consumer review; every part is retained.'}
(ROOT / 'transport_normal53_original.py').write_bytes(source)
(ROOT / 'REVIEW_FIX.diff').write_bytes(diff)
(ROOT / 'STATIC_REVIEW.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
print(json.dumps({'status': report['status'], 'reader': pin(source), 'diff': pin(diff),
                  'static_review': pin((ROOT / 'STATIC_REVIEW.json').read_bytes()),
                  'original_functions': len(preserved), 'network_executed': False}, indent=2))
