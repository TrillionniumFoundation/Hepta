"""Prepare an unbound two-file runner by reversible edits; execute no product."""
from pathlib import Path
import ast
import difflib
import hashlib
import json

BASE = Path(__file__).resolve().parent
OLD = BASE.parent / 'archive-lz-normal-author-v1/next-plan/inputs'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def assignment(source, name):
    nodes = [n for n in ast.parse(source).body if isinstance(n, ast.Assign)
             and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]
    assert len(nodes) == 1, name
    return ast.get_source_segment(source, nodes[0])


def replace_one(source, old, new, changes, label):
    assert source.count(old) == 1, (label, source.count(old))
    changes.append({'label': label, 'before': old, 'after': new, 'occurrences': 1})
    return source.replace(old, new)


sources = {
    'observe_native_prepare.py': (OLD / 'prior-observer.py').read_bytes(),
    '.github/workflows/hia-fresh-preseed-normal.yml': (OLD / 'prior-workflow.yml').read_bytes(),
}
preserved = {
    'observe_native_construct_export.py': (OLD / 'prior-construct-observer.py').read_bytes(),
    '.github/workflows/hia-construct-export-authority-entry.yml': (OLD / 'prior-construct-workflow.yml').read_bytes(),
}
for path, raw in {**sources, **preserved}.items():
    target = BASE / 'before' / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)
assert pin(sources['observe_native_prepare.py'])['git_blob'] == 'b6d1ae494c650152c6b71c8c923db63bb1b860d0'
assert pin(preserved['observe_native_construct_export.py'])['git_blob'] == '9093b3e7390e32f0729b89a249e2f2c643915516'

old_source = sources['observe_native_prepare.py'].decode()
source = old_source
changes = []
source = replace_one(source, 'HEAD = \'5b9134b9c512d7c273149db8d0ecb88d017ce196\'',
    '# Bind these literals only to the final source and its actual source52 original.\n'
    'HEAD = None\nSOURCE_COUNT = None\nSOURCE_BYTES = None', changes, 'final source HEAD and full-map extents')
source = replace_one(source, "TREE = 'a9bf82a65c945918194e53c88372e963c432f960'", 'TREE = None', changes, 'final source tree')
source = replace_one(source,
    "RUNNER_BRANCH = 'audit/hia-authority-entry-fresh-preseed-normal-actions-38b4-v1'",
    "RUNNER_BRANCH = 'audit/hia-final-common-fresh-preseed-normal-actions-38b4-v1'", changes, 'dedicated future runner branch')
for name in ('SOURCE_CONTROL_HEAD', 'SOURCE_CONTROL_TREE', 'SOURCE_CONTROL_RUN', 'SOURCE_CONTROL_JOB'):
    source = replace_one(source, assignment(source, name), name + ' = None', changes, name)
old_bound = assignment(source, 'BOUND_INPUTS')
value = ast.literal_eval(ast.parse(old_bound).body[0].value)
value['source_control'] = None
source = replace_one(source, old_bound, 'BOUND_INPUTS = ' + repr(value), changes, 'final source52 artifact, original seven-root transport unchanged')
extent_lines = [line for line in source.splitlines(keepends=True)
                if '11247' in line or '704642940' in line]
assert len(extent_lines) == 4
assert source.count('11247') == source.count('704642940') == 3
for index, old_line in enumerate(extent_lines):
    new_line = old_line.replace('11247', 'SOURCE_COUNT').replace('704642940', 'SOURCE_BYTES')
    source = replace_one(source, old_line, new_line, changes,
                         'exact current source denominator statement ' + str(index + 1))
guard = (
    "if any(value is None for value in (HEAD, TREE, SOURCE_COUNT, SOURCE_BYTES,\n"
    "        SOURCE_CONTROL_HEAD, SOURCE_CONTROL_TREE, SOURCE_CONTROL_RUN, SOURCE_CONTROL_JOB,\n"
    "        BOUND_INPUTS['source_control'])):\n"
    "    raise ValueError('final source and its actual source52 originals are unbound; no native stage may run')\n"
)
source = replace_one(source, 'if OUT.exists() or TMP.exists():', guard + 'if OUT.exists() or TMP.exists():', changes, 'explicit unbound refusal before any output or product operation')
ast.parse(source)
reverse = source
for row in reversed(changes):
    assert reverse.count(row['after']) == row['occurrences'], row['label']
    reverse = reverse.replace(row['after'], row['before'])
assert reverse == old_source

old_workflow = sources['.github/workflows/hia-fresh-preseed-normal.yml'].decode()
workflow = old_workflow
workflow_changes = []
for old, new, label in (
    ('name: Fresh authority-and-entry preseed and normal preparation',
     'name: Fresh final-source preseed and normal preparation', 'display name'),
    ('      - audit/hia-authority-entry-fresh-preseed-normal-actions-38b4-v1',
     '      - audit/hia-final-common-fresh-preseed-normal-actions-38b4-v1', 'only future runner branch'),
    ('  group: hia-authority-entry-fresh-preseed-normal-actions-38b4-v1',
     '  group: hia-final-common-fresh-preseed-normal-actions-38b4-v1', 'independent concurrency group'),
    ('          ref: 5b9134b9c512d7c273149db8d0ecb88d017ce196',
     '          ref: UNBOUND_FINAL_PRODUCT_COMMIT', 'unbound product checkout'),
):
    workflow = replace_one(workflow, old, new, workflow_changes, label)
reverse_workflow = workflow
for row in reversed(workflow_changes):
    assert reverse_workflow.count(row['after']) == 1
    reverse_workflow = reverse_workflow.replace(row['after'], row['before'])
assert reverse_workflow == old_workflow

new_files = {'observe_native_prepare.py': source.encode(),
             '.github/workflows/hia-fresh-preseed-normal.yml': workflow.encode()}
for name, raw in new_files.items():
    target = BASE / 'after' / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)

old_lines = old_source.splitlines(keepends=True)
owner = ''.join(old_lines[557:587])
assert len(owner.encode()) == 1347 and old_source.count(owner) == source.count(owner) == 2
assert pin(owner.encode())['sha256'] == '70e628ef528db97d34ef7b41c9d2a94870e9ac14a1b4fc31f129e6481e01a259'
old_funcs = {n.name: ast.get_source_segment(old_source, n) for n in ast.parse(old_source).body if isinstance(n, ast.FunctionDef)}
new_funcs = {n.name: ast.get_source_segment(source, n) for n in ast.parse(source).body if isinstance(n, ast.FunctionDef)}
assert set(old_funcs) == set(new_funcs)
changed_functions = [name for name in old_funcs if old_funcs[name] != new_funcs[name]]
assert changed_functions == ['capture', 'read_source_control'], changed_functions
for name in changed_functions:
    assert new_funcs[name].replace('SOURCE_COUNT', '11247').replace('SOURCE_BYTES', '704642940') == old_funcs[name]
old_try = next(n for n in ast.parse(old_source).body if isinstance(n, ast.Try))
new_try = next(n for n in ast.parse(source).body if isinstance(n, ast.Try))
old_handler_start = old_try.handlers[0].lineno
new_handler_start = new_try.handlers[0].lineno
old_tail = ''.join(old_source.splitlines(keepends=True)[old_handler_start - 1:])
new_tail = ''.join(source.splitlines(keepends=True)[new_handler_start - 1:])
assert old_tail == new_tail
diff = ''.join(''.join(difflib.unified_diff(sources[name].decode().splitlines(keepends=True),
        new_files[name].decode().splitlines(keepends=True), fromfile='a/' + name, tofile='b/' + name))
        for name in sources)
(BASE / 'SOURCE.diff').write_text(diff)
binding = {
    'status': 'UNBOUND_NOT_DISPATCHED', 'pending_source_literals': ['HEAD', 'TREE', 'SOURCE_COUNT', 'SOURCE_BYTES'],
    'pending_actual_control_literals': ['SOURCE_CONTROL_HEAD', 'SOURCE_CONTROL_TREE', 'SOURCE_CONTROL_RUN',
                                       'SOURCE_CONTROL_JOB', "BOUND_INPUTS['source_control']"],
    'pending_workflow_literal': 'UNBOUND_FINAL_PRODUCT_COMMIT',
    'exact_old_source52_protocol_retained': True,
    'source52_is_required_on_the_final_source': True,
    'if_final_control_protocol_differs': 'Stop and review a separate explicit reader delta; do not relabel old52 qualification.',
    'existing_16_seed_inputs_and_7_roots_require_final_full_byte_verification': True,
    'no_native_or_installed_fixture_added': True,
    'branch_not_created': 'audit/hia-final-common-fresh-preseed-normal-actions-38b4-v1',
}
(BASE / 'PENDING_BINDINGS.json').write_text(json.dumps(binding, indent=2) + '\n')
report = {
    'schema': 'hepta.audit.final-normal-runner-static.v1', 'status': 'PASS_STATIC_UNBOUND',
    'source_imported': False, 'native_executed': False, 'workflow_or_ref_created': False,
    'before': {name: pin(raw) for name, raw in {**sources, **preserved}.items()},
    'after': {name: pin(raw) for name, raw in new_files.items()},
    'observer_replacements': changes, 'workflow_replacements': workflow_changes,
    'complete_observer_inverse_equal': True, 'complete_workflow_inverse_equal': True,
    'functions_total': len(old_funcs), 'functions_full_bytes_equal': len(old_funcs) - len(changed_functions),
    'changed_functions': changed_functions,
    'changed_function_scope': 'Only four exact denominator statements (three count and three byte-total occurrences), replaced by frozen target declaration slots.',
    'owner_block': pin(owner.encode()), 'owner_blocks_count': 2,
    'complete_except_finally_tail': pin(old_tail.encode()),
    'source52_tests': 52, 'source52_test_seconds': 180, 'source52_cleanup_seconds': [3, 3],
    'native_preseed_calls': 61, 'seed_sources': 16, 'seed_products': 6,
    'normal_calls': 11, 'native_preseed_each_seconds': 30,
    'host_modules_seconds': 120, 'native_contract_seconds': 30,
    'two_outer_owner_seconds': [600, 600], 'term_seconds': 3, 'kill_seconds': 3,
    'diff': pin(diff.encode()),
}
(BASE / 'SOURCE_REVIEW.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
print(json.dumps({'after': report['after'], 'diff': report['diff'],
                  'functions': [report['functions_full_bytes_equal'], report['functions_total']],
                  'except_finally': report['complete_except_finally_tail']}, indent=2))
