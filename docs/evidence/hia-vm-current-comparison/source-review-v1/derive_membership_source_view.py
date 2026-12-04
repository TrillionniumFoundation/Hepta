"""Data-only adaptation of the retained opcode-membership source proof."""
from pathlib import Path
from hashlib import sha256, sha1
import ast
import copy
import difflib
import json

BASE = Path(__file__).resolve().parent
NAME = 'tests/test_hia_program_runtime_opcode_membership.py'
OLD_GIT = '941db992978fab97934392c33c4a49d88509f922'
CURRENT = 'b03a46457d90500075b917eb63f809a0dec0c926226b0cd7c6af7f62c0f10097'
INSERT = '''def membership_source(raw):
    """Retain the 639e membership proof as its explicitly named source domain.

    Current Machine observations below still execute the actual current class.
    The separate current-comparison controls prove its b03->639e relation;
    this historical source view does not claim to verify that new AST change.
    """
    digest = sha256(raw).hexdigest() if type(raw) is bytes else None
    if digest == _CURRENT:
        return raw
    if digest != _COMPARISON_SUCCESSOR:
        raise ValueError("unlisted comparison successor for membership history")
    previous, inverse = source_history._PACKAGE_PREDECESSORS[digest]
    if previous != _CURRENT:
        raise ValueError("comparison predecessor is not the complete 639e source")
    lines = raw.splitlines(keepends=True)
    for start, stop, replacement in reversed(inverse):
        lines[start:stop] = [replacement]
    restored = b"".join(lines)
    if sha256(restored).hexdigest() != _CURRENT:
        raise ValueError("complete 639e membership source differs")
    return restored


'''

def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}


def once(value, old, new):
    assert value.count(old) == 1
    return value.replace(old, new)


def main():
    before = (BASE/'source'/NAME).read_bytes()
    assert pin(before)['git_blob'] == OLD_GIT
    current = before.decode()
    anchor = '_CURRENT = \'639eb998926598a5af1268098667c419591c3b5da983f008d30e6f9c01f226ca\'\n'
    after_anchor = anchor + '_COMPARISON_SUCCESSOR = ' + repr(CURRENT) + '\n'
    current = once(current, anchor, after_anchor)
    current = once(current, 'def previous_source(raw):\n', INSERT+'def previous_source(raw):\n    raw = membership_source(raw)\n')
    method_anchor = '    def test_whole_source_inverse_and_single_AST_change(self):\n        raw = Path(runtime.__file__).read_bytes()\n'
    method_current = '    def test_whole_source_inverse_and_single_AST_change(self):\n        raw = membership_source(Path(runtime.__file__).read_bytes())\n'
    current = once(current, method_anchor, method_current)
    inverse = current.replace(method_current, method_anchor).replace(
        INSERT+'def previous_source(raw):\n    raw = membership_source(raw)\n',
        'def previous_source(raw):\n').replace(after_anchor, anchor)
    assert inverse.encode() == before
    old_tree, new_tree = ast.parse(before), ast.parse(current)
    methods_before = {n.name: n for n in ast.walk(old_tree) if isinstance(n, ast.FunctionDef) and n.name.startswith('test_')}
    methods_after = {n.name: n for n in ast.walk(new_tree) if isinstance(n, ast.FunctionDef) and n.name.startswith('test_')}
    assert methods_before.keys() == methods_after.keys()
    for name, node in methods_after.items():
        if name == 'test_whole_source_inverse_and_single_AST_change':
            value = node.body[0].value
            assert isinstance(value, ast.Call) and isinstance(value.func, ast.Name) and value.func.id == 'membership_source'
            assert len(value.args) == 1 and not value.keywords
            node.body[0].value = value.args[0]
        assert ast.dump(node, include_attributes=False) == ast.dump(methods_before[name], include_attributes=False)
    raw = current.encode()
    target = BASE/'candidate'/NAME
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)
    report = {'schema': 'hepta.vm.comparison.membership-history-source-view.v1',
        'before': pin(before), 'after': pin(raw), 'path': NAME,
        'whole_byte_inverse': True, 'original_method_count': len(methods_before),
        'all_original_assertions_preserved': True,
        'all_original_method_ast_equal_after_one_data_view_inverse': True,
        'historical_source_domain': '639e -> 76f1 opcode-membership change',
        'actual_current_machine_domain': 'b03 comparison successor still used by ordinary semantic method bindings',
        'current_comparison_ast_qualification': 'requires separate full-current control; not borrowed from historical source view',
        'tests_executed': False}
    for name,value in [('membership-source-view.json', json.dumps(report, indent=2, sort_keys=True)+'\n'),
                       ('membership.forward.diff', ''.join(difflib.unified_diff(before.decode().splitlines(True), current.splitlines(True),'a/'+NAME,'b/'+NAME))),
                       ('membership.inverse.diff', ''.join(difflib.unified_diff(current.splitlines(True),before.decode().splitlines(True),'b/'+NAME,'a/'+NAME)))]:
        with (BASE/name).open('x') as f:f.write(value)
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
