"""Isolated candidate for the retained real reader, never a production pass.

Coalesce the three equal-prefix compare.eq/ne/lt token probes. The caller must
pin and admit the original reader first. Only readonly equal-offset loads move;
all length guards, accepted tokens, return offsets and fallback code remain.
"""
import ast
from copy import deepcopy


def shape(node):
    return ast.dump(node, include_attributes=False)


def prefix(node):
    if not (isinstance(node, ast.If) and isinstance(node.test, ast.BoolOp)
            and isinstance(node.test.op, ast.And) and len(node.test.values) == 2):
        raise ValueError("expected ordered prefix and bound guard")
    test = node.test.values[0]
    if not (isinstance(test, ast.Compare) and isinstance(test.left, ast.Name)
            and test.left.id == "part" and len(test.ops) == 1
            and isinstance(test.ops[0], ast.Eq)
            and len(test.comparators) == 1
            and isinstance(test.comparators[0], ast.Constant)):
        raise ValueError("expected exact full-word prefix")
    return test.comparators[0].value


def group_compare_probes(original):
    result = deepcopy(original)
    if result.name != "opcode_end" or not isinstance(result.body[0], ast.If):
        raise ValueError("not the original opcode reader")
    if any(isinstance(n, ast.Name) and n.id == "compare_tail" for n in ast.walk(result)):
        raise ValueError("candidate name collision")
    probes = result.body[0].body
    expected_prefix = int.from_bytes(b"compare.", "little")
    selected = []
    for index, node in enumerate(probes):
        try:
            value = prefix(node)
        except ValueError:
            continue
        if value == expected_prefix:
            selected.append(index)
    if len(selected) != 3:
        raise ValueError("expected all three comparison probes exactly once")
    first = probes[selected[0]]
    load = None
    return_shape = None
    tail_values = []
    arms = []
    for index in selected:
        node = probes[index]
        if shape(node.test) != shape(first.test) or node.orelse or len(node.body) != 1:
            raise ValueError("comparison guard mismatch")
        arm = node.body[0]
        if not (isinstance(arm, ast.If) and not arm.orelse
                and len(arm.body) == 1 and isinstance(arm.body[0], ast.Return)
                and isinstance(arm.test, ast.Compare) and len(arm.test.ops) == 1
                and isinstance(arm.test.ops[0], ast.Eq)
                and len(arm.test.comparators) == 1
                and isinstance(arm.test.comparators[0], ast.Constant)
                and isinstance(arm.test.left, ast.Call)
                and isinstance(arm.test.left.func, ast.Name)
                and arm.test.left.func.id == "load_word"):
            raise ValueError("comparison probe shape mismatch")
        if load is None:
            load = deepcopy(arm.test.left)
            return_shape = shape(arm.body[0])
        if shape(arm.test.left) != shape(load) or shape(arm.body[0]) != return_shape:
            raise ValueError("different read extent or return offset")
        tail_values.append(arm.test.comparators[0].value)
        new_arm = deepcopy(arm)
        new_arm.test.left = ast.Name(id="compare_tail", ctx=ast.Load())
        arms.append(new_arm)
    expected_tails = [int.from_bytes(x[-8:], "little")
                      for x in (b"compare.eq(", b"compare.ne(", b"compare.lt(")]
    if tail_values != expected_tails:
        raise ValueError("comparison token set or order changed")
    for index in range(selected[0] + 1, selected[-1]):
        if index not in selected and prefix(probes[index]) == expected_prefix:
            raise ValueError("intervening probe is not mutually exclusive")
    first.body = [ast.Assign(targets=[ast.Name(id="compare_tail", ctx=ast.Store())],
                             value=load)] + arms
    for index in reversed(selected[1:]):
        del probes[index]
    return ast.fix_missing_locations(result)
