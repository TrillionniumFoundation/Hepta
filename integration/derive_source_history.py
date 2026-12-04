"""Author exact current VM source history; no runtime or native code executes."""
from pathlib import Path
import ast
import hashlib
import importlib.util
import json
import textwrap

HERE = Path(__file__).resolve().parent
VM = HERE.parent / 'source49-hotpath-source-review-v1'

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def assignment(raw, name):
    tree = ast.parse(raw)
    rows = [n for n in tree.body if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]
    assert len(rows) == 1
    return ast.literal_eval(rows[0].value)

def set_assignment(raw, name, value):
    tree = ast.parse(raw)
    node = next(n for n in tree.body if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == name for t in n.targets))
    lines = raw.splitlines(keepends=True)
    lines[node.lineno - 1:node.end_lineno] = [name + ' = ' + repr(value) + '\n']
    return ''.join(lines)

def definitions(raw):
    return {n.name: ast.get_source_segment(raw, n) for n in ast.parse(raw).body
            if isinstance(n, (ast.FunctionDef, ast.ClassDef))}

def exact(text, before, after):
    assert before != after and text.count(before) == 1
    return text.replace(before, after, 1)

def main():
    old_runtime = (VM / 'source/hepta/hia_program_runtime.py').read_bytes()
    current_runtime = (VM / 'candidate/hepta/hia_program_runtime.py').read_bytes()
    old_dispatch = (VM / 'source/hepta/hia_program_runtime_dispatch.py').read_bytes()
    current_dispatch = (VM / 'candidate/hepta/hia_program_runtime_dispatch.py').read_bytes()
    assert pin(old_runtime)['git_blob'] == '54a54bc2268877202063c9a063c7ede7f116dba7'
    assert pin(current_runtime)['git_blob'] == 'ef5847ef2b2f1dfcd8acb2e859686c7a3b390607'
    assert pin(old_dispatch)['git_blob'] == '462d83999d0366ab12b2d2f24dcdd17d954a1ad5'
    assert pin(current_dispatch)['git_blob'] == '85c47991146bc4b2d7a4d582f53684a4e8bf9496'
    author_path = VM / 'derive_comparison_candidate.py'
    author = author_path.read_text()
    old_comparison = assignment(author, 'OLD').encode()
    new_comparison = assignment(author, 'NEW').encode()
    assert current_runtime.count(new_comparison) == old_runtime.count(old_comparison) == 1
    assert current_runtime.replace(new_comparison, old_comparison, 1) == old_runtime
    main_node = next(n for n in ast.parse(author).body if isinstance(n, ast.FunctionDef) and n.name == 'main')
    assignments = {n.targets[0].id: n.value for n in main_node.body if isinstance(n, ast.Assign)
                   and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)}
    old_validation = ast.literal_eval(assignments['old_validation']).encode()
    validation_template = ast.literal_eval(assignments['new_validation'].func.value)
    expression = ast.unparse(ast.parse(textwrap.dedent(new_comparison.decode())).body[0].value.elts[0])
    new_validation = validation_template.replace('EXPRESSION', repr(expression)).encode()
    dispatch_edits = ((pin(old_runtime)['sha256'].encode(), pin(current_runtime)['sha256'].encode()),
                      (old_validation, new_validation))
    restored = current_dispatch
    for old, new in reversed(dispatch_edits):
        assert restored.count(new) == 1
        restored = restored.replace(new, old, 1)
    assert restored == old_dispatch

    carrier_path = 'tools/hia_bootstrap_carrier_predecessor.py'
    carrier_old = (HERE / 'before' / carrier_path).read_text()
    prior_runtime = old_runtime.replace(assignment(carrier_old, '_RUNTIME_NEW'),
                                        assignment(carrier_old, '_RUNTIME_OLD'), 1)
    assert pin(prior_runtime) == assignment(carrier_old, 'RUNTIME_PRIOR')
    # One complete contiguous source splice retains the original inverse and
    # all unchanged original tests, including their one-splice forward check.
    left, right = prior_runtime.splitlines(True), current_runtime.splitlines(True)
    first = 0
    while left[first] == right[first]:
        first += 1
    last = 0
    while left[-last - 1] == right[-last - 1]:
        last += 1
    old_span, new_span = b''.join(left[first:len(left)-last]), b''.join(right[first:len(right)-last])
    assert prior_runtime.count(old_span) == current_runtime.count(new_span) == 1
    assert prior_runtime.replace(old_span, new_span, 1) == current_runtime
    assert current_runtime.replace(new_span, old_span, 1) == prior_runtime
    carrier_new = carrier_old
    carrier_values = {'RUNTIME_CURRENT': pin(current_runtime), '_RUNTIME_OLD': old_span, '_RUNTIME_NEW': new_span}
    for key, value in carrier_values.items():
        carrier_new = set_assignment(carrier_new, key, value)
    assert definitions(carrier_new) == definitions(carrier_old)
    normalized = carrier_new
    for key in carrier_values:
        normalized = set_assignment(normalized, key, assignment(carrier_old, key))
    assert normalized == carrier_old

    binding_path = 'tools/hia_source8_dispatch_binding_history.py'
    binding_old = (HERE / 'before' / binding_path).read_text()
    binding_constants = (
        '\n# Exact general comparison source successor, before the retained fixed relation.\n'
        'EXACT_COMPARISON_DISPATCH = ' + repr({k: pin(current_dispatch)[k] for k in ('bytes', 'sha256')}) + '\n'
        'EXACT_COMPARISON_RUNTIME = ' + repr({k: pin(current_runtime)[k] for k in ('bytes', 'sha256')}) + '\n'
        '_COMPARISON_RUNTIME_OLD = ' + repr(old_comparison) + '\n'
        '_COMPARISON_RUNTIME_NEW = ' + repr(new_comparison) + '\n'
        '_COMPARISON_DISPATCH_EDITS = ' + repr(dispatch_edits) + '\n\n')
    helper = '''def restore_exact_comparison(raw, runtime):
    """Recover both complete preceding sources; execute neither VM."""
    if pin(raw) != EXACT_COMPARISON_DISPATCH or pin(runtime) != EXACT_COMPARISON_RUNTIME:
        raise ValueError('exact comparison dispatch/runtime sources are mixed or unreviewed')
    if runtime.count(_COMPARISON_RUNTIME_NEW) != 1:
        raise ValueError('exact comparison runtime inverse is not unique')
    prior_runtime = runtime.replace(_COMPARISON_RUNTIME_NEW, _COMPARISON_RUNTIME_OLD, 1)
    prior_dispatch = raw
    for before, after in reversed(_COMPARISON_DISPATCH_EDITS):
        if prior_dispatch.count(after) != 1:
            raise ValueError('exact comparison dispatcher inverse is not unique')
        prior_dispatch = prior_dispatch.replace(after, before, 1)
    if pin(prior_runtime) != RUNTIME_PIN or pin(prior_dispatch) != CURRENT_DISPATCH:
        raise ValueError('exact comparison complete predecessors differ')
    if (prior_runtime.count(_COMPARISON_RUNTIME_OLD) != 1
            or prior_runtime.replace(_COMPARISON_RUNTIME_OLD, _COMPARISON_RUNTIME_NEW, 1) != runtime):
        raise ValueError('exact comparison complete runtime forward replay differs')
    replay = prior_dispatch
    for before, after in _COMPARISON_DISPATCH_EDITS:
        if replay.count(before) != 1:
            raise ValueError('exact comparison dispatcher forward replay is not unique')
        replay = replay.replace(before, after, 1)
    if replay != raw:
        raise ValueError('exact comparison complete dispatcher forward replay differs')
    return prior_dispatch, prior_runtime


'''
    original_start = 'def restore_dispatch(raw, runtime, frozen):\n    """Invert the sole reviewed hash literal and replay all original bytes."""\n'
    successor_start = original_start + ('    if pin(raw) == EXACT_COMPARISON_DISPATCH or pin(runtime) == EXACT_COMPARISON_RUNTIME:\n'
                                        '        raw, runtime = restore_exact_comparison(raw, runtime)\n')
    old_review = "'dispatch_binding': {'current': CURRENT_DISPATCH, 'prior': PRIOR_DISPATCH,\n                                 'runtime': RUNTIME_PIN, 'fixture': {'path': FIXTURE, **FIXTURE_PIN}},"
    new_review = "'dispatch_binding': {'current': pin(self.captures[DISPATCH]), 'prior': PRIOR_DISPATCH,\n                                 'runtime': pin(self.captures[RUNTIME]),\n                                 'retained_current': CURRENT_DISPATCH, 'retained_runtime': RUNTIME_PIN,\n                                 'fixture': {'path': FIXTURE, **FIXTURE_PIN}},"
    binding_edits = (
        ('_EXECUTED_PATH = Path(__file__).resolve(strict=True)\n', binding_constants + '_EXECUTED_PATH = Path(__file__).resolve(strict=True)\n'),
        (original_start, helper + successor_start),
        (old_review, new_review),
    )
    binding_new = binding_old
    for before, after in binding_edits:
        binding_new = exact(binding_new, before, after)
    normalized = binding_new
    for before, after in reversed(binding_edits):
        normalized = exact(normalized, after, before)
    assert normalized == binding_old
    old_defs, new_defs = definitions(binding_old), definitions(binding_new)
    assert set(new_defs) - set(old_defs) == {'restore_exact_comparison'}
    assert {name for name in old_defs if old_defs[name] != new_defs[name]} == {'restore_dispatch', 'BindingHistory'}

    generation_path = 'tools/hia_current_source_generation.py'
    generation_old = (HERE / 'before' / generation_path).read_text()
    binding_pin = {key: pin(binding_new.encode())[key] for key in ('bytes', 'sha256')}
    generation_new = set_assignment(generation_old, 'SOURCE8_DISPATCH_BINDING_READER_PIN', binding_pin)
    declaration = 'SOURCE8_DISPATCH_BINDING_READER = '
    marker = next(line for line in generation_new.splitlines(True) if line.startswith(declaration))
    new_marker = ('SOURCE8_DISPATCH_EXACT_COMPARISON = '
                  + repr({k: pin(current_dispatch)[k] for k in ('bytes', 'sha256')}) + '\n' + marker)
    generation_new = exact(generation_new, marker, new_marker)
    old_branch = '            if pin(dispatch_raw) == SOURCE8_DISPATCH_CURRENT:\n'
    new_branch = '            if pin(dispatch_raw) in (SOURCE8_DISPATCH_CURRENT, SOURCE8_DISPATCH_EXACT_COMPARISON):\n'
    generation_new = exact(generation_new, old_branch, new_branch)
    normalized = exact(generation_new, new_branch, old_branch)
    normalized = exact(normalized, new_marker, marker)
    normalized = set_assignment(normalized, 'SOURCE8_DISPATCH_BINDING_READER_PIN', assignment(generation_old, 'SOURCE8_DISPATCH_BINDING_READER_PIN'))
    assert normalized == generation_old
    products = {carrier_path: (carrier_old, carrier_new), binding_path: (binding_old, binding_new),
                generation_path: (generation_old, generation_new)}
    output = HERE / 'after'
    assert not output.exists()
    rows = []
    for path, (before, after) in products.items():
        ast.parse(after)
        target = output / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(after)
        rows.append({'path': path, 'before': pin(before.encode()), 'after': pin(after.encode())})
    report = {'schema': 'hepta.f29.vm-comparison-source-history-author.v1',
        'status': 'PASS_EXACT_SOURCE_AUTHOR_ONLY', 'source_parent': '0054e4851ddaffe4cb8caa10de25a886d4f8bcb7',
        'products': rows, 'runtime_current': pin(current_runtime), 'runtime_prior': pin(prior_runtime),
        'dispatch_current': pin(current_dispatch), 'dispatch_previous': pin(old_dispatch),
        'all_original_carrier_function_and_class_definitions_unchanged': True,
        'carrier_current_constants': carrier_values,
        'binding_exact_edits': binding_edits,
        'generation_exact_nonpin_edits': ((marker, new_marker), (old_branch, new_branch)),
        'all_three_whole_source_inverse_exact': True,
        'fixed_history_fixtures_modified': False, 'retained_Source8_reader_modified': False,
        'original_tests_or_budgets_modified': False, 'native_or_product_executed': False,
        'whole_native_or_source_gate_qualified': False}
    report['carrier_current_constants'] = {key: repr(value) for key, value in carrier_values.items()}
    (HERE / 'source-author.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('carrier_current_constants','binding_exact_edits','generation_exact_nonpin_edits')}))

if __name__ == '__main__':
    main()
