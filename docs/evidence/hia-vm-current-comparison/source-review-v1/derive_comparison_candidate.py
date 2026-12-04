"""Data-only author of the exact-int comparison candidate; executes no product code."""
from pathlib import Path
from hashlib import sha256, sha1
import ast
import copy
import difflib
import json
import textwrap

BASE = Path(__file__).resolve().parent
SOURCE = BASE / 'source'
AFTER = BASE / 'candidate'
PINS = {
    'hepta/hia_program_runtime.py': '54a54bc2268877202063c9a063c7ede7f116dba7',
    'hepta/hia_program_runtime_dispatch.py': '462d83999d0366ab12b2d2f24dcdd17d954a1ad5',
    'hepta/hia_reference_runtime_sources.py': 'b661a95fac51977cff85ef5cc2e8610ecf0f776d',
}
OLD_SHA = '639eb998926598a5af1268098667c419591c3b5da983f008d30e6f9c01f226ca'
OLD = '''            result = [{"compare.eq": a == b, "compare.ne": a != b,
                       "compare.lt": a < b, "compare.le": a <= b,
                       "compare.gt": a > b, "compare.ge": a >= b}[op]]
'''
NEW = '''            # Builtin type from a literal never reads a caller's __class__ or
            # mutable type/int/str globals. Foreign values retain every original
            # comparison, including exceptions from a nonselected operator.
            result = [
                (a == b if op == "compare.eq" else a != b if op == "compare.ne"
                 else a < b if op == "compare.lt" else a <= b if op == "compare.le"
                 else a > b if op == "compare.gt" else a >= b)
                if ((0).__class__.__class__(op) is "".__class__
                    and (0).__class__.__class__(a) is (0).__class__
                    and (0).__class__.__class__(b) is (0).__class__
                    and op in {"compare.eq", "compare.ne", "compare.lt",
                               "compare.le", "compare.gt", "compare.ge"})
                else {"compare.eq": a == b, "compare.ne": a != b,
                      "compare.lt": a < b, "compare.le": a <= b,
                      "compare.gt": a > b, "compare.ge": a >= b}[op]]
'''

def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def exact_replace(text, before, after):
    if text.count(before) != 1:
        raise ValueError('nonunique complete replacement')
    return text.replace(before, after)


def main():
    before = {name: (SOURCE / name).read_bytes() for name in PINS}
    for name, raw in before.items():
        if pin(raw)['git_blob'] != PINS[name]:
            raise ValueError('source differs: ' + name)
    runtime = exact_replace(before['hepta/hia_program_runtime.py'].decode(), OLD, NEW)
    current_sha = sha256(runtime.encode()).hexdigest()
    # A complete inverse establishes that no tick, trap, loan or constructor
    # expression changed. Only this comparison result expression is replaced.
    assert runtime.replace(NEW, OLD).encode() == before['hepta/hia_program_runtime.py']
    old_tree = ast.parse(before['hepta/hia_program_runtime.py'])
    new_tree = ast.parse(runtime)
    original_value = ast.parse(textwrap.dedent(OLD)).body[0].value
    candidate_value = ast.parse(textwrap.dedent(NEW)).body[0].value
    expected = ast.dump(candidate_value, include_attributes=False)
    matches = [(node, field, value) for node in ast.walk(new_tree)
               for field, value in ast.iter_fields(node)
               if isinstance(value, ast.AST) and ast.dump(value, include_attributes=False) == expected]
    assert len(matches) == 1
    node, field, value = matches[0]
    setattr(node, field, copy.deepcopy(original_value))
    assert ast.dump(new_tree, include_attributes=False) == ast.dump(old_tree, include_attributes=False)
    assert ast.dump(candidate_value.elts[0].orelse, include_attributes=False) == ast.dump(original_value.elts[0], include_attributes=False)

    dispatch = before['hepta/hia_program_runtime_dispatch.py'].decode()
    dispatch = exact_replace(dispatch, OLD_SHA, current_sha)
    old_validation = '''    value = branch[1].value
    if (not isinstance(value, ast.List) or len(value.elts) != 1
            or not isinstance(value.elts[0], ast.Subscript)
            or ast.unparse(value.elts[0].slice) != "op"
            or not isinstance(value.elts[0].value, ast.Dict)):
        raise ValueError("the fixed comparison lookup changed")
    table = value.elts[0].value
'''
    expression = ast.unparse(candidate_value.elts[0])
    new_validation = '''    value = branch[1].value
    if not isinstance(value, ast.List) or len(value.elts) != 1:
        raise ValueError("the fixed comparison lookup changed")
    selection = value.elts[0]
    if isinstance(selection, ast.IfExp):
        # The current whole-source pin admits this one exact builtin-only
        # successor. Retain the complete current assignment as the fallback;
        # a selected prepared instruction may fold only its immutable opcode.
        expected = ast.parse(EXPRESSION, mode="eval").body
        if ast.dump(selection, include_attributes=False) != ast.dump(expected, include_attributes=False):
            raise ValueError("the fixed builtin comparison guard changed")
        selection = selection.orelse
    if (not isinstance(selection, ast.Subscript)
            or ast.unparse(selection.slice) != "op"
            or not isinstance(selection.value, ast.Dict)):
        raise ValueError("the fixed comparison lookup changed")
    table = selection.value
'''.replace('EXPRESSION', repr(expression))
    dispatch = exact_replace(dispatch, old_validation, new_validation)
    assert dispatch.replace(new_validation, old_validation).replace(current_sha, OLD_SHA).encode() == before['hepta/hia_program_runtime_dispatch.py']

    history = before['hepta/hia_reference_runtime_sources.py'].decode()
    history = exact_replace(history,
        'PACKAGE_SCALAR_SHA256 = CURRENT_OPCODE_MEMBERSHIP_SHA256\n',
        f"CURRENT_EXACT_COMPARISON_SHA256 = '{current_sha}'\n"
        'PACKAGE_SCALAR_SHA256 = CURRENT_EXACT_COMPARISON_SHA256\n')
    history = exact_replace(history,
        'CURRENT_PREPARED_RUNTIME_SHA256, CURRENT_OPCODE_MEMBERSHIP_SHA256))',
        'CURRENT_PREPARED_RUNTIME_SHA256, CURRENT_OPCODE_MEMBERSHIP_SHA256, CURRENT_EXACT_COMPARISON_SHA256))')
    history = exact_replace(history,
        '    OPCODE_MEMBERSHIP_SHA256, CURRENT_PREPARED_RUNTIME_SHA256, CURRENT_OPCODE_MEMBERSHIP_SHA256,\n',
        '    OPCODE_MEMBERSHIP_SHA256, CURRENT_PREPARED_RUNTIME_SHA256, CURRENT_OPCODE_MEMBERSHIP_SHA256, CURRENT_EXACT_COMPARISON_SHA256,\n')
    start = runtime[:runtime.index(NEW)].count('\n')
    stop = start + NEW.count('\n')
    inverse_source = ('# Restore the exact preceding ordinary operation before all retained\n'
                      '# historical relations. This is data custody, not executed old code.\n'
                      f'_CURRENT_EXACT_COMPARISON_INVERSE = (({start}, {stop}, {OLD.encode()!r}),)\n\n')
    history = exact_replace(history, '_PACKAGE_PREDECESSORS = {\n',
        inverse_source + '_PACKAGE_PREDECESSORS = {\n'
        '    CURRENT_EXACT_COMPARISON_SHA256: (CURRENT_OPCODE_MEMBERSHIP_SHA256, _CURRENT_EXACT_COMPARISON_INVERSE),\n')
    restored = runtime.splitlines(keepends=True)
    restored[start:stop] = [OLD]
    assert ''.join(restored).encode() == before['hepta/hia_program_runtime.py']
    products = {
        'hepta/hia_program_runtime.py': runtime.encode(),
        'hepta/hia_program_runtime_dispatch.py': dispatch.encode(),
        'hepta/hia_reference_runtime_sources.py': history.encode(),
    }
    rows = []
    forward, inverse = [], []
    for name, raw in products.items():
        ast.parse(raw)
        path = AFTER / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(raw)
        rows.append({'path': name, 'before': pin(before[name]), 'after': pin(raw)})
        forward.extend(difflib.unified_diff(before[name].decode().splitlines(True), raw.decode().splitlines(True), 'a/' + name, 'b/' + name))
        inverse.extend(difflib.unified_diff(raw.decode().splitlines(True), before[name].decode().splitlines(True), 'b/' + name, 'a/' + name))
    report = {'schema': 'hepta.vm.exact-comparison.source-candidate.v1',
        'status': 'SOURCE_ONLY_CANDIDATE_NOT_EXECUTED', 'files': rows,
        'runtime_change': 'one comparison result expression; complete old dictionary fallback preserved',
        'exact_runtime_ast_inverse': True, 'exact_complete_runtime_byte_inverse': True,
        'exact_complete_dispatch_byte_inverse': True,
        'new_history_inverse': {'start': start, 'stop': stop, 'predecessor_sha256': OLD_SHA},
        'native_or_product_execution': False, 'source_controls_executed': False,
        'source49_executed': False, 'loan_fast_path_added': False,
        'performance_improvement_measured': False,
        'remaining_test_integration': 'Original opcode-membership controls retain their 639e historical relation; add explicit current-to-639e source view and new exact-int semantic controls before execution.'}
    for name, value in [('source-candidate.json', json.dumps(report, indent=2, sort_keys=True) + '\n'),
                        ('forward.diff', ''.join(forward)), ('inverse.diff', ''.join(inverse))]:
        with (BASE / name).open('x') as stream:
            stream.write(value)
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
