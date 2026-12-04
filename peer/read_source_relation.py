"""Independent data-only review of F29's three source-history product changes.

Parses complete source as data. It neither imports a producer nor executes a VM,
native image, unit test, or original qualification gate.
"""
from pathlib import Path
import ast
import hashlib
import json
import time

HERE = Path(__file__).resolve().parent
WORK = HERE.parent
SOURCE = WORK / 'f29-source-history-integration-v1'
VM = WORK / 'source49-hotpath-source-review-v1'
EXPECTED = {
    'tools/hia_bootstrap_carrier_predecessor.py': (
        '593955b5bf87efffe19920c5c129a78bd4a2cb89',
        '63545e9f4e7dbfc3c6cc41ddf77250edc7f39341'),
    'tools/hia_source8_dispatch_binding_history.py': (
        '8c1501802ed8b80adcc53e55a7cd9f37fc042bff',
        'd54ca5adc52ca25b5ae1306ea2d9703e0b0ac35b'),
    'tools/hia_current_source_generation.py': (
        '62f41236bc2d70780ba1da2e177d5b1aafe72671',
        'ba6b640bd2059694acf05c4be400b773706de9ac'),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, 'immutable complete bytes required')
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def short(raw):
    return {k: v for k, v in pin(raw).items() if k != 'git_blob'}


def source(path):
    raw = path.read_bytes()
    raw.decode('utf-8', errors='strict')
    ast.parse(raw)
    return raw


def nodes(raw):
    return ast.parse(raw).body


def assignment(raw, name):
    matches = [n for n in nodes(raw) if isinstance(n, ast.Assign)
               and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]
    require(len(matches) == 1, 'assignment domain differs: ' + name)
    return matches[0]


def value(raw, name):
    return ast.literal_eval(assignment(raw, name).value)


def segment(raw, node):
    lines = raw.splitlines(keepends=True)
    start = min([node.lineno, *[n.lineno for n in getattr(node, 'decorator_list', [])]])
    return b''.join(lines[start - 1:node.end_lineno])


def replace_assignment(raw, name, replacement):
    original = segment(raw, assignment(raw, name))
    require(raw.count(original) == 1, 'assignment text is not unique: ' + name)
    return raw.replace(original, replacement, 1)


def definitions(raw):
    return {n.name: segment(raw, n) for n in nodes(raw)
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}


def methods(raw, class_name):
    cls = next(n for n in nodes(raw) if isinstance(n, ast.ClassDef) and n.name == class_name)
    return {n.name: segment(raw, n) for n in cls.body if isinstance(n, ast.FunctionDef)}


def exact(raw, old, new):
    if type(old) is str:
        old, new = old.encode(), new.encode()
    require(old != new and raw.count(old) == 1, 'exact splice is absent or repeated')
    return raw.replace(old, new, 1)


def main():
    started = time.monotonic_ns()
    author = json.loads((SOURCE / 'source-author.json').read_bytes())
    git = json.loads((HERE / 'git-source-readback.json').read_bytes())
    require(author['source_parent'] == git['parent_commit'] == '0054e4851ddaffe4cb8caa10de25a886d4f8bcb7', 'parent differs')
    require(git['parent_tree'] == '1dfd5d3dd4fab01b1c6a47dff0f50b6d30c5b065' and not git['parent_tree_truncated'], 'parent tree differs')
    parents = {row['path']: row for row in git['selected_parent_entries']}
    require({p.relative_to(SOURCE / 'after').as_posix() for p in (SOURCE / 'after').rglob('*') if p.is_file()} == set(EXPECTED), 'product scope differs')
    before, after = {}, {}
    for path, (old_pin, new_pin) in EXPECTED.items():
        before[path] = source(SOURCE / 'before' / path)
        after[path] = source(SOURCE / 'after' / path)
        require(pin(before[path])['git_blob'] == old_pin == parents[path]['sha'], 'old whole source differs: ' + path)
        require(pin(after[path])['git_blob'] == new_pin, 'new whole source differs: ' + path)
        for prefix, raw in (('before/', before[path]), ('after/', after[path])):
            row = next(r for r in git['six_full_source_reads'] if r['path'] == prefix + path)
            require(row['complete_fresh_git_equals_actual_file'] and row['git_blob'] == pin(raw)['git_blob'], 'fresh whole Git readback differs')
        report_row = next(r for r in author['products'] if r['path'] == path)
        require(report_row['before'] == pin(before[path]) and report_row['after'] == pin(after[path]), 'author pin differs')

    current_runtime = source(VM / 'candidate/hepta/hia_program_runtime.py')
    old_runtime = source(VM / 'source/hepta/hia_program_runtime.py')
    current_dispatch = source(VM / 'candidate/hepta/hia_program_runtime_dispatch.py')
    old_dispatch = source(VM / 'source/hepta/hia_program_runtime_dispatch.py')
    for raw, expected in ((current_runtime, 'ef5847ef2b2f1dfcd8acb2e859686c7a3b390607'),
                          (old_runtime, '54a54bc2268877202063c9a063c7ede7f116dba7'),
                          (current_dispatch, '85c47991146bc4b2d7a4d582f53684a4e8bf9496'),
                          (old_dispatch, '462d83999d0366ab12b2d2f24dcdd17d954a1ad5')):
        require(pin(raw)['git_blob'] == expected, 'complete VM input differs')
    require(parents['hepta/hia_program_runtime.py']['sha'] == pin(current_runtime)['git_blob'] and parents['hepta/hia_program_runtime_dispatch.py']['sha'] == pin(current_dispatch)['git_blob'], 'current pair differs from F28')

    carrier = 'tools/hia_bootstrap_carrier_predecessor.py'
    old, new = before[carrier], after[carrier]
    normalized = new
    changed_constants = ('RUNTIME_CURRENT', '_RUNTIME_OLD', '_RUNTIME_NEW')
    for name in changed_constants:
        normalized = replace_assignment(normalized, name, segment(old, assignment(old, name)))
    require(normalized == old, 'carrier whole inverse differs')
    require(definitions(new) == definitions(old), 'carrier original function/class text changed')
    require(value(new, 'RUNTIME_CURRENT') == pin(current_runtime), 'carrier whole current pin differs')
    def invert(raw, span_new, span_old):
        require(raw.count(span_new) == 1, 'runtime inverse multiplicity differs')
        prior = raw.replace(span_new, span_old, 1)
        require(prior.count(span_old) == 1 and prior.replace(span_old, span_new, 1) == raw, 'runtime whole forward differs')
        return prior
    original = invert(old_runtime, value(old, '_RUNTIME_NEW'), value(old, '_RUNTIME_OLD'))
    require(original == invert(current_runtime, value(new, '_RUNTIME_NEW'), value(new, '_RUNTIME_OLD')), 'new carrier did not reach the same entire original')
    require(pin(original) == value(old, 'RUNTIME_PRIOR') == value(new, 'RUNTIME_PRIOR'), 'carrier original whole identity differs')
    require(pin(original)['git_blob'] == 'ec1022db9b980ab86ee76295345741d3001cf49d' and len(original) == 52245, 'carrier original pin differs')
    carrier_review = {
        'only_three_constant_assignments_changed': list(changed_constants),
        'original_full_definitions_unchanged': sorted(definitions(old)),
        'full_inverse_and_forward_equal': True,
        'complete_original_runtime': pin(original),
        'current_full_runtime': pin(current_runtime),
        'one_contiguous_span': {
            'old_offset': original.index(value(new, '_RUNTIME_OLD')),
            'new_offset': current_runtime.index(value(new, '_RUNTIME_NEW')),
            'old_span': pin(value(new, '_RUNTIME_OLD')),
            'new_span': pin(value(new, '_RUNTIME_NEW')),
            'both_multiplicities': 1,
        },
    }

    binding = 'tools/hia_source8_dispatch_binding_history.py'
    old, new = before[binding], after[binding]
    normalized = new
    for previous, successor in reversed(author['binding_exact_edits']):
        normalized = exact(normalized, successor, previous)
    require(normalized == old, 'binding whole inverse differs')
    replay = old
    for previous, successor in author['binding_exact_edits']:
        replay = exact(replay, previous, successor)
    require(replay == new, 'binding whole forward differs')
    old_defs, new_defs = definitions(old), definitions(new)
    require(set(new_defs) - set(old_defs) == {'restore_exact_comparison'}, 'binding new definition domain differs')
    require({name for name in old_defs if old_defs[name] != new_defs[name]} == {'restore_dispatch', 'BindingHistory'}, 'binding changed definitions differ')
    old_methods, new_methods = methods(old, 'BindingHistory'), methods(new, 'BindingHistory')
    require(set(new_methods) == set(old_methods) and {k for k in old_methods if old_methods[k] != new_methods[k]} == {'review'}, 'binding class behavior changed')
    new_restore = next(n for n in nodes(new) if isinstance(n, ast.FunctionDef) and n.name == 'restore_dispatch')
    old_restore = next(n for n in nodes(old) if isinstance(n, ast.FunctionDef) and n.name == 'restore_dispatch')
    require(ast.dump(ast.Module(body=[new_restore.body[0], *new_restore.body[2:]], type_ignores=[]), include_attributes=False) == ast.dump(ast.Module(body=old_restore.body, type_ignores=[]), include_attributes=False), 'original restore body changed')
    require(ast.unparse(new_restore.body[1].test) == 'pin(raw) == EXACT_COMPARISON_DISPATCH or pin(runtime) == EXACT_COMPARISON_RUNTIME', 'mixed-pair routing differs')
    helper = next(n for n in nodes(new) if isinstance(n, ast.FunctionDef) and n.name == 'restore_exact_comparison')
    require([x.arg for x in helper.args.args] == ['raw', 'runtime'] and not helper.args.defaults and not helper.args.kwonlyargs, 'new helper introduced dynamic input domain')
    require(not any(isinstance(n, (ast.Import, ast.ImportFrom)) or (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ('eval', 'exec', 'compile', '__import__', 'open')) for n in ast.walk(helper)), 'new helper executes source or opens arbitrary paths')
    require(ast.unparse(helper.body[1].test) == 'pin(raw) != EXACT_COMPARISON_DISPATCH or pin(runtime) != EXACT_COMPARISON_RUNTIME', 'strict whole-pair admission differs')
    require(value(new, 'EXACT_COMPARISON_DISPATCH') == short(current_dispatch) and value(new, 'EXACT_COMPARISON_RUNTIME') == short(current_runtime), 'new exact pair pins differ')
    restored_runtime = invert(current_runtime, value(new, '_COMPARISON_RUNTIME_NEW'), value(new, '_COMPARISON_RUNTIME_OLD'))
    require(restored_runtime == old_runtime and short(old_runtime) == value(new, 'RUNTIME_PIN'), 'binding runtime inverse differs')
    edits = value(new, '_COMPARISON_DISPATCH_EDITS')
    require(type(edits) is tuple and len(edits) == 2, 'dispatch edit count differs')
    previous = current_dispatch
    for left, right in reversed(edits):
        previous = exact(previous, right, left)
    require(previous == old_dispatch and short(previous) == value(new, 'CURRENT_DISPATCH'), 'binding dispatch inverse differs')
    for left, right in edits:
        previous = exact(previous, left, right)
    require(previous == current_dispatch, 'binding dispatch forward differs')
    fixture = (SOURCE / 'before/tests/fixtures/hia_source8_dispatch_runtime_binding_v1.json').read_bytes()
    require(short(fixture) == value(new, 'FIXTURE_PIN') == value(old, 'FIXTURE_PIN'), 'retained fixture whole pin differs')
    relation = json.loads(fixture)
    require(relation['current_dispatch'] == short(old_dispatch) and relation['runtime'] == short(old_runtime), 'retained relation identities differ')
    splice = relation['splice']; offset = splice['offset']
    before_hash, after_hash = bytes.fromhex(splice['prior_hex']), bytes.fromhex(splice['current_hex'])
    require(old_dispatch[offset:offset+64] == after_hash and after_hash == short(old_runtime)['sha256'].encode(), 'retained source literal differs')
    retained_dispatch = old_dispatch[:offset] + before_hash + old_dispatch[offset+64:]
    require(short(retained_dispatch) == relation['prior_dispatch'] == value(new, 'PRIOR_DISPATCH'), 'full retained dispatch differs')
    require(retained_dispatch[:offset] + after_hash + retained_dispatch[offset+64:] == old_dispatch, 'retained complete forward differs')
    require(all(relation[k] is False for k in ('current_product_execution_qualified','original_authorities_changed','original_test_methods_changed','physical_projection_is_current_source')), 'retained qualification flags changed')
    retained = source(SOURCE / 'before/tools/hia_source8_builder_history.py')
    require(short(retained) == value(new, 'READER_PIN') == value(old, 'READER_PIN'), 'retained reader changed')
    require(value(retained, 'INTRODUCED_INPUTS')[value(new, 'DISPATCH')] == short(retained_dispatch), 'retained reader does not admit exact reconstructed dependency')
    binding_review = {
        'whole_inverse_and_forward_equal': True,
        'new_function': 'restore_exact_comparison',
        'old_function_body_preserved_after_one_strict_prefix': 'restore_dispatch',
        'class_only_review_labels_changed': True,
        'physical_capture_projection_and_terminal_functions_full_text_unchanged': True,
        'new_pair': {'dispatch': pin(current_dispatch), 'runtime': pin(current_runtime)},
        'complete_retained_pair': {'dispatch': pin(old_dispatch), 'runtime': pin(old_runtime)},
        'fixture': pin(fixture), 'retained_reader': pin(retained),
        'retained_dispatch_after_original_fixture': pin(retained_dispatch),
        'mixed_new_old_current_pair_admission': 'REFUSE: either new identity routes to helper; helper requires both complete new identities',
        'all_unknown_complete_sources': 'REFUSE unless they exactly match an explicitly retained whole pair; no prefix/sample acceptance',
        'new_dynamic_source_execution_or_custom_path_parameter': False,
    }

    generation = 'tools/hia_current_source_generation.py'
    old, new = before[generation], after[generation]
    normalized = new
    for previous, successor in reversed(author['generation_exact_nonpin_edits']):
        normalized = exact(normalized, successor, previous)
    normalized = replace_assignment(normalized, 'SOURCE8_DISPATCH_BINDING_READER_PIN', segment(old, assignment(old, 'SOURCE8_DISPATCH_BINDING_READER_PIN')))
    require(normalized == old, 'generation whole inverse differs')
    require(value(new, 'SOURCE8_DISPATCH_BINDING_READER_PIN') == short(after[binding]), 'generation does not bind complete new reader')
    require(value(new, 'SOURCE8_DISPATCH_EXACT_COMPARISON') == short(current_dispatch), 'generation new dispatch identity differs')
    old_defs, new_defs = definitions(old), definitions(new)
    require(set(new_defs) == set(old_defs) and {n for n in old_defs if old_defs[n] != new_defs[n]} == {'prepare'}, 'generation definition delta differs')
    old_branch, new_branch = author['generation_exact_nonpin_edits'][1]
    require(exact(new_defs['prepare'], new_branch, old_branch) == old_defs['prepare'], 'generation prepare changed beyond one selector')
    unchanged = []
    for f in sorted((SOURCE / 'before').rglob('*')):
        if not f.is_file():
            continue
        path = f.relative_to(SOURCE / 'before').as_posix()
        if path in EXPECTED:
            continue
        raw = f.read_bytes()
        require(path in parents and parents[path]['sha'] == pin(raw)['git_blob'], 'retained original input differs from F28: ' + path)
        require(not (SOURCE / 'after' / path).exists(), 'retained source/test included in mutation scope')
        unchanged.append({'path': path, **pin(raw)})

    actual_path = SOURCE / 'actual-v1/report.json'
    actual_raw = actual_path.read_bytes()
    actual = json.loads(actual_raw)
    groups = actual['groups']
    require([g['summary']['tests_run'] for g in groups] == [38, 33, 12], 'original reported executed test domain differs')
    require([g['passed'] for g in groups] == [True, False, True], 'original mixed outcomes were relabeled')
    require([g['owner']['returncode'] for g in groups] == [0, 1, 0], 'original owner statuses differ')
    require(all(g['owner']['qualification_seconds'] == 60 and g['owner']['cleanup_seconds'] == 3 for g in groups), 'source budget changed')
    require(all(not g['summary']['failures'] and not g['summary']['skipped'] for g in groups), 'reported assertions/skip differ')
    require(len(groups[1]['summary']['errors']) == 1 and 'setUpClass (tests.test_hia_source8_builder_history.Source8BuilderHistoryTests)' == groups[1]['summary']['errors'][0][0], 'retained setup error differs')
    require(sum(g['summary']['tests_run'] for g in groups) == 83 and len(groups[1]['summary']['planned_test_ids']) - groups[1]['summary']['tests_run'] == 17, 'missing original count differs')
    actual_boundary = {
        'report_full_pin': pin(actual_raw),
        'root_owned_execution_not_repeated_by_this_reader': True,
        'report_read_in_full_raw_streams_and_8603_source_stamps_not_independently_rechecked_here': True,
        'groups': [{k: g[k] for k in ('group', 'elapsed_ns', 'passed', 'stdout', 'stderr', 'summary')} for g in groups],
        'executed_source_methods': 83, 'additional_original_methods_not_executed': 17,
        'original_history_group_status': 'FAIL', 'whole_source_gate_status': 'OPEN',
    }
    report = {
        'schema': 'hepta.f29.independent-source-history-review.v1',
        'verdict': 'SOURCE_GO_THREE_PRODUCT_PATHS_ONLY',
        'parent_commit': git['parent_commit'], 'parent_tree': git['parent_tree'],
        'products': [{'path': p, 'before': pin(before[p]), 'after': pin(after[p])} for p in EXPECTED],
        'fresh_git_readback_record': pin((HERE / 'git-source-readback.json').read_bytes()),
        'author_source': pin((SOURCE / 'derive_source_history.py').read_bytes()),
        'author_report': pin((SOURCE / 'source-author.json').read_bytes()),
        'carrier': carrier_review, 'binding': binding_review,
        'generation': {
            'whole_inverse_equal': True,
            'only_changed_original_definition': 'prepare',
            'only_function_change': 'add exact 24719-byte dispatcher to existing strict binding selector',
            'entire_binding_reader_pin': short(after[binding]),
            'existing_loaded_reader_and_physical_capture_checks_unchanged': True,
            'unknown_dispatch_legacy_path': 'unchanged Source8.prepare still requires its complete four fixed introduced-input identities; this is a separately named historical data domain, not current execution qualification',
        },
        'unchanged_retained_sources_fixtures_and_original_tests': unchanged,
        'custom_path_and_source_execution_review': {
            'new_helper_uses_only_two_complete_immutable_byte_values': True,
            'no_new_eval_exec_compile_import_or_file_open': True,
            'fixed_canonical_DISPATCH_RUNTIME_FIXTURE_and_reader_paths_unchanged': True,
            'existing_root_take_hooks_retained': True,
            'binding_capture_crosschecks_callback_against_independent_full_physical_read_before_and_after': True,
            'existing_symlink_regular_file_link_count_descriptor_stamp_and_final_no_callback_reread_checks_full_text_unchanged': True,
            'capture_inventory_and_original_private_projection_rechecked': True,
            'physical_current_and_projected_prior_report_domains_are_distinct': True,
            'no_new_claim_of_sandboxing_arbitrary_in_process_python_monkeypatches': True,
        },
        'actual_controls_boundary': actual_boundary,
        'findings': [],
        'open_items': [
            'The unchanged Source8BuilderHistoryTests class still has an original-domain setup error; 17 methods were not executed. A separate exact original-domain projection must preserve that class and all its frozen source assertions.',
            'Original full derivation/Source49/Source72/native/installed qualification is not granted by this data/source review.',
        ],
        'native_or_vm_executed': False, 'tests_reexecuted': False,
        'product_or_reference_files_modified': False,
        'elapsed_ns': str(time.monotonic_ns() - started),
    }
    output = HERE / 'independent-report.json'
    output.write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
    print(json.dumps({'verdict': report['verdict'], 'report': pin(output.read_bytes()), 'elapsed_ns': report['elapsed_ns'], 'products': len(EXPECTED), 'executed_original_and_new_controls': 83, 'original_methods_still_open': 17}))


if __name__ == '__main__':
    main()
