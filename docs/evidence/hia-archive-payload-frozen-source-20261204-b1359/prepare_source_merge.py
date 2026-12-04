"""Read exact captured Git sources and prepare a three-site host-only merge.

This program parses source text. It does not import product modules or run any
native image, provider, private study, or CI job.
"""
from pathlib import Path
import ast
import difflib
import hashlib
import json


ROOT = Path(__file__).resolve().parent
INPUTS = json.loads((ROOT / 'INPUTS.json').read_text())
FILES = {row['key']: row for row in INPUTS['files']}


def pin(text):
    raw = text.encode('utf-8')
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def replace_exact(text, old, new):
    assert old != new and text.count(old) == 1
    return text.replace(old, new, 1)


def definitions(text):
    return {node.name: ast.get_source_segment(text, node)
            for node in ast.parse(text).body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}


def main():
    old = FILES['old_runner']['content']
    upstream = FILES['main_runner']['content']
    current = FILES['a2_runner']['content']
    assert pin(old)['git_blob'] == '555f9bdeb5916676db04aacb9332ecea391523a0'
    assert pin(upstream)['git_blob'] == '2b5a95799e0e249d8e8f4ef9c987d282de5769ab'
    assert pin(current)['git_blob'] == 'f9b961e734a809352ad974751bfc787fc2a2bd4e'
    assert set(row['filename'] for row in INPUTS['compare']['files']) == {
        'docs/HIA_SELFHOST_CORE_SUPPORT.json', 'hepta/hia_agent_runner.py',
        'tests/test_hia_agent_runner_sealed.py'}
    target = next(node for node in ast.parse(upstream).body
                  if isinstance(node, ast.FunctionDef) and node.name == '_sealed_native_functions')
    first = min([target.lineno] + [node.lineno for node in target.decorator_list])
    helper = ''.join(upstream.splitlines(True)[first - 1:target.end_lineno])
    assert helper.startswith('@contextmanager\n') and helper.endswith('\n')
    start = '    # Load the exact opened inode via procfs, not a pathname that can be\n'
    end = '        observations, total_ns, calls = [], 0, 0\n'
    old_block = old[old.index(start):old.index(end, old.index(start))]
    new_start = '    # An open ordinary inode can still be overwritten after its last hash.\n'
    new_block = upstream[upstream.index(new_start):upstream.index(end, upstream.index(new_start))]
    replacements = [
        ('from contextlib import ExitStack\n', 'from contextlib import ExitStack, contextmanager\n'),
        ('def main():\n', helper + '\n\ndef main():\n'),
        (old_block, new_block),
    ]
    merged = current
    for before, after in replacements:
        merged = replace_exact(merged, before, after)
    inverse = merged
    for before, after in reversed(replacements):
        inverse = replace_exact(inverse, after, before)
    assert inverse == current
    before_definitions, after_definitions = definitions(current), definitions(merged)
    assert set(after_definitions) == set(before_definitions) | {'_sealed_native_functions'}
    unchanged = sorted(set(before_definitions) - {'main'})
    assert all(before_definitions[key] == after_definitions[key] for key in unchanged)
    assert after_definitions['_sealed_native_functions'] == definitions(upstream)['_sealed_native_functions']
    assert replace_exact(before_definitions['main'], old_block, new_block) == after_definitions['main']
    compile(merged, 'hepta/hia_agent_runner.py', 'exec')
    test = FILES['main_test']['content']
    compile(test, 'tests/test_hia_agent_runner_sealed.py', 'exec')
    assert pin(test)['git_blob'] == 'b2fa3c20286a81f0292133ddc14a65758f0de4aa'
    contract_path = Path('/home/hia-archive-payload-author-original-47442786625-b1359-v1/LOG-CONTRACT.json')
    contract = json.loads(contract_path.read_text())
    domain = contract['source_identity']['files']
    assert len(domain) == 1909
    for path in ('hepta/hia_agent_runner.py', 'tests/test_hia_agent_runner_sealed.py'):
        assert path not in domain
    candidate = ROOT / 'candidate'
    (candidate / 'hepta').mkdir(parents=True, exist_ok=True)
    (candidate / 'tests').mkdir(parents=True, exist_ok=True)
    (candidate / 'hepta/hia_agent_runner.py').write_bytes(merged.encode())
    (candidate / 'tests/test_hia_agent_runner_sealed.py').write_bytes(test.encode())
    patch = ''.join(difflib.unified_diff(current.splitlines(True), merged.splitlines(True),
                                       fromfile='a2/hepta/hia_agent_runner.py',
                                       tofile='merged/hepta/hia_agent_runner.py'))
    (ROOT / 'MERGE.patch').write_text(patch)
    dependencies = json.loads((ROOT / 'DEPENDENCIES.json').read_text())
    report = {
        'schema': 'hepta.hia.main-687-host-merge-source-review.v1',
        'base_main': '7ee785c601009ffe1ae4b215fe20cf4e3232391a',
        'new_main': '687d389ead4be9bfe2636bb7018b86955c3061e9',
        'a2': 'abbe539b7883817b2f6478e22638dd673be6d41d',
        'upstream_compare': {'ahead_by': INPUTS['compare']['ahead_by'],
                             'behind_by': INPUTS['compare']['behind_by'],
                             'changed_paths': [row['filename'] for row in INPUTS['compare']['files']]},
        'inputs': {key: {'path': row['path'], 'ref': row['ref'], **pin(row['content'])}
                   for key, row in FILES.items()},
        'candidate': {'hepta/hia_agent_runner.py': pin(merged),
                      'tests/test_hia_agent_runner_sealed.py': pin(test)},
        'source_relations': {'three_exact_edit_sites': True,
                             'whole_inverse_equals_a2': True,
                             'upstream_helper_definition_byte_equal': True,
                             'upstream_new_test_byte_equal': True,
                             'main_only_replaces_original_load_block': True,
                             'unchanged_a2_top_level_definitions': unchanged,
                             'python_syntax_only_checked': True},
        'normal_native_contract': {'path': 'docs/HIA_SELFHOST_CORE_SUPPORT.json',
                                   **pin(contract_path.read_text()),
                                   'source_file_count': len(domain),
                                   'both_host_delta_paths_outside_source_identity_files': True,
                                   'new_main_915_source_contract_must_not_replace_this_contract': True},
        'dependency_source_read': [{**pin(row['content']), 'path': row['path']} for row in dependencies],
        'scope': {'product_imports': 0, 'native_executions': 0, 'provider_calls': 0,
                  'ci_dispatches': 0, 'upstream_native_tests_reexecuted': False,
                  'new_candidate_runtime_qualified': False, 'whole_cold_qualified': False},
        'observed_semantics': [
            'The unchanged A2 compatibility main still used an ordinary opened inode after its hash.',
            'The added upstream context manager seals the already checked data and checks actual resolved entries before calls.',
            'ExitStack releases its own dlopen reference before closing its sealed descriptor; the upstream cleanup body is copied exactly.',
            'All A2 direct-call, reference, terminal classification, resource, and receipt functions remain byte-identical.',
            'A2 actual normal native contract is retained; old upstream 915-entry host contract is not substituted.',
        ],
    }
    (ROOT / 'REVIEW.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'candidate': report['candidate'], 'unchanged_definitions': len(unchanged),
                      'whole_inverse': True, 'scope': report['scope']}))


if __name__ == '__main__':
    main()
