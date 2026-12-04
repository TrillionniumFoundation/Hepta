"""Independent data-only AST proof of the exact proposed fixed-write changes.

This does not import the author transform, compile HIA, or execute native code.
Every syntax node must be unchanged, except complete consecutive put statements
wrapped by one fixed-view guard and an otherwise identical word-store branch.
"""
import ast
from collections import Counter
import copy
from hashlib import sha1, sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent
BASE = ROOT / 'f25-original-ci-root/current-driver-policy.py.txt'
PROPOSAL = ROOT / 'f25-cold-fixed-writes-v1/candidate-policy.py.txt'
EXPECTED = {
    'original': 'c6db79b56e2b7b391e0934bf4ab30daeb355ca9b1e72122277c6e83ff57d3ee5',
    'candidate': '8c15c7099315806b9faf9b1c04078f5ffe24e9cd68a9f68785b173be56d8956f',
}


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def shape(node):
    return ast.dump(node, include_attributes=False)


def put(statement, name):
    if not (isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call)):
        return None
    call = statement.value
    if not (isinstance(call.func, ast.Name) and call.func.id == name
            and len(call.args) == 3 and not call.keywords):
        return None
    buf, offset, value = call.args
    if not (isinstance(buf, ast.Name) and buf.id in ('w', 'o')
            and isinstance(offset, ast.Constant) and type(offset.value) is int
            and 0 <= offset.value <= 4194296):
        return None
    return buf.id, offset.value, value


groups, approved = [], set()


def compare(old, new, path='module', function=None):
    if isinstance(old, list):
        assert isinstance(new, list), path
        if all(isinstance(x, ast.stmt) for x in old + new):
            left = right = 0
            while left < len(old) and right < len(new):
                node = new[right]
                count = len(node.orelse) if isinstance(node, ast.If) else 0
                slow = [put(s, 'put') for s in node.orelse] if count >= 2 else []
                if slow and all(slow) and [shape(x) for x in old[left:left + count]] == [shape(x) for x in node.orelse]:
                    assert len(node.body) == count, path
                    fast = [put(s, 'word_store') for s in node.body]
                    assert all(fast), path
                    buffer = slow[0][0]
                    assert all(row[0] == buffer for row in slow + fast), path
                    offsets = [row[1] for row in slow]
                    extent = max(offsets) + 8
                    guard = ast.parse(f'length({buffer}) >= {extent}', mode='eval').body
                    assert shape(node.test) == shape(guard), path
                    for original, replacement in zip(node.orelse, node.body):
                        restored = copy.deepcopy(replacement)
                        restored.value.func.id = 'put'
                        assert shape(original) == shape(restored), path
                    assert function not in ('put', 'call'), function
                    groups.append({'function': function, 'syntax_path': path + f'[{left}]',
                                   'buffer': buffer, 'extent': extent, 'offsets': offsets,
                                   'values_in_original_order': [ast.unparse(row[2]) for row in slow],
                                   'value_calls': sorted(Counter(n.func.id for row in slow for n in ast.walk(row[2])
                                                               if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)).items())})
                    approved.add(id(node))
                    left += count
                    right += 1
                else:
                    compare(old[left], node, path + f'[{left}]', function)
                    left += 1
                    right += 1
            assert left == len(old) and right == len(new), (path, left, right)
        else:
            assert len(old) == len(new), path
            for i, (a, b) in enumerate(zip(old, new)):
                compare(a, b, path + f'[{i}]', function)
    elif isinstance(old, ast.AST):
        assert type(old) is type(new), (path, type(old), type(new))
        if isinstance(old, ast.FunctionDef):
            function = old.name
        assert old._fields == new._fields, path
        for name in old._fields:
            compare(getattr(old, name), getattr(new, name), path + '.' + name, function)
    else:
        assert old == new, (path, old, new)


class Restore(ast.NodeTransformer):
    def visit_If(self, node):
        if id(node) in approved:
            return node.orelse
        return self.generic_visit(node)


def main():
    original, candidate = BASE.read_bytes(), PROPOSAL.read_bytes()
    assert sha256(original).hexdigest() == EXPECTED['original']
    assert sha256(candidate).hexdigest() == EXPECTED['candidate']
    before, after = ast.parse(original), ast.parse(candidate)
    assert (ast.unparse(before) + '\n').encode() == original
    assert (ast.unparse(after) + '\n').encode() == candidate
    compare(before, after)
    assert len(groups) == 45 and sum(len(x['offsets']) for x in groups) == 178
    restored = (ast.unparse(Restore().visit(after)) + '\n').encode()
    assert restored == original
    functions = {f.name: f for f in before.body}
    rewritten = sorted({x['function'] for x in groups})
    values = Counter()
    for group in groups:
        values.update(dict(group['value_calls']))
    # Operand helpers are read-only in this fixed source: keep their complete
    # bodies in the evidence so a reviewer need not rely on this classification.
    value_helpers = {}
    for name in sorted(values):
        if name in functions:
            raw = ast.get_source_segment(original.decode(), functions[name]).encode()
            value_helpers[name] = {**pin(raw), 'complete_source': raw.decode()}
    summary = json.loads((ROOT / 'f25-original-ci-root/formal-profile-summary.json').read_bytes())
    count = summary['complete_records']
    report = {
        'schema': 'hepta.cold-fixed-writes-independent-source-review.v1',
        'native_executed': False, 'performance_measured': False,
        'original': pin(original), 'candidate': pin(candidate),
        'whole_syntax_tree_unchanged_except_45_approved_wrappers': True,
        'complete_original_byte_inverse': pin(restored),
        'put_and_call_helpers_unchanged': True,
        'functions_total': len(before.body), 'functions_changed': rewritten,
        'groups': groups, 'groups_count': len(groups),
        'put_calls_rewritten': sum(len(g['offsets']) for g in groups),
        'normal_driver_views': {'w': 4194304, 'o': 128},
        'all_group_extents_fit_normal_driver_views': all(g['extent'] <= {'w': 4194304, 'o': 128}[g['buffer']] for g in groups),
        'maximum_extent_by_buffer': {b: max(g['extent'] for g in groups if g['buffer'] == b) for b in ('w', 'o')},
        'operand_call_counts_in_static_groups': dict(values),
        'complete_operand_helper_source': value_helpers,
        'record_path_operation_count_estimate': {
            'evidence_head': summary['head'], 'actually_read_complete_records': count,
            'node_put_calls_per_admitted_record': 10,
            'journal_header_put_calls_per_completed_record': 13,
            'calls_eliminable_for_these_two_blocks_on_observed_record_count': 23 * count,
            'old_helper_full_view_length_comparisons': 46 * count,
            'new_group_length_comparisons': 2 * count,
            'not_an_instrumented_runtime_count': True,
            'not_cpu_time_or_measured_gain': True,
            'partial_failed_record_is_included_in_observed_record_count': True,
        },
        'source_size_increase_bytes': len(candidate) - len(original),
        'remaining_qualification': [
            'Keep digest_memo=False historical whole-policy identity and exact call/put helpers unchanged.',
            'Generate the current bulk-word document and retain its complete source-to-Core-to-projection-to-native image chain.',
            'Use existing preseed current-driver derivation and preserve stage_orchestration bootstrap-driver whole-image equality.',
            'Retain the original 1 MiB packer image limit and measure actual compiled image growth.',
            'Existing frame-only controls/benchmark do not exercise the 45 added groups as isolated native blocks.',
            'Run original complete 60-phase / 479882-node cold gate with original 180-second work and 3-second cleanup, all plan/source pins and trace preserved.',
            'Measure same-environment whole cold results and costs before asserting performance benefit.',
        ],
        'semantic_review': {
            'same_word_store_primitive_as_existing_put_full_view_branch': True,
            'extra_guard_only_reads_fixed_mutbuf_view_extent': True,
            'value_evaluation_remains_once_immediately_before_corresponding_write': True,
            'read_after_write_alias_order_preserved': True,
            'short_view_keeps_original_byte_partial_writes_and_first_trap': True,
            'guard_constant_additions_do_not_overflow_u64': True,
            'generic_invalid_python_objects_not_in_typed_hia_mutbuf_abi': True,
            'step_or_tick_count_equality_not_claimed': True,
        },
    }
    (HERE / 'report.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'passed_source_review': True, 'groups': len(groups),
                      'rewritten_put_calls': report['put_calls_rewritten'],
                      'maximum_extent': report['maximum_extent_by_buffer'],
                      'record_path_calls_eliminable_estimate': 23 * count,
                      'native_executed': False, 'performance_measured': False}))


if __name__ == '__main__':
    main()
