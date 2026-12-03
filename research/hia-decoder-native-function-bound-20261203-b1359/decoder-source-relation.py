"""Admit only the four pure stack-slot substitutions against the complete old source."""
from __future__ import annotations

import ast
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys


ROOT = Path('/workspace/scratch/b1359c98bba6/hepta-decoder')
OUTPUT = Path('/workspace/scratch/b1359c98bba6/decoder-native-compile-v1')
AUTHOR = 'tools/generate_hia_safe_core_x64_decode.py'
SOURCE = 'examples/hia_bootstrap/safe_core_x64_decode.hepta'
BASE = 'd9d8e465703fa1cbb866b1d05b98a4ee6b54184e'
sys.path.insert(0, str(ROOT))


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def original(path):
    return subprocess.check_output(['git', '--no-replace-objects', '-C', str(ROOT), 'show', BASE + ':' + path])


old = original(AUTHOR)
new = (ROOT / AUTHOR).read_bytes()
helper = 'def mv_stack_slot(address:u64) -> u64:\n    return MV_STACK + address - MV_STACK_BASE\n\n'
comment = ("# Inline the pure stack-offset arithmetic at its four call sites to keep\n"
           "# this decoder within the native compiler's original 128-function bound.\n")
changes = [(helper, '', 1),
           ('mv_stack_slot(sp - 8)', '(MV_STACK + (sp - 8) - MV_STACK_BASE)', 1),
           ('mv_stack_slot(sp)', '(MV_STACK + sp - MV_STACK_BASE)', 1),
           ('mv_stack_slot(address)', '(MV_STACK + address - MV_STACK_BASE)', 2),
           ('def mv_control(w:mutbuf', comment + 'def mv_control(w:mutbuf', 1)]
forward = old.decode()
for before, after, count in changes:
    assert forward.count(before) == count, (before, forward.count(before))
    forward = forward.replace(before, after)
assert forward.encode() == new
inverse = new.decode()
for before, after, count in reversed(changes[1:]):
    assert inverse.count(after) == count, (after, inverse.count(after))
    inverse = inverse.replace(after, before)
anchor = 'def mv_caller_preserved(w:mutbuf) -> bool:'
assert inverse.count(anchor) == 1
inverse = inverse.replace(anchor, helper + anchor)
assert inverse.encode() == old

def author(raw, label):
    namespace = {'__name__': 'decoder_relation_' + label, '__file__': str(ROOT / AUTHOR)}
    exec(compile(raw, str(ROOT / AUTHOR), 'exec'), namespace)
    return namespace

old_module = author(old, 'original')
new_module = author(new, 'current')
assert old_module['FIELDS'] == new_module['FIELDS']
assert old_module['query_source']() == new_module['query_source']()
old_ast = ast.parse(old_module['SOURCE'] + old_module['query_source']())
new_ast = ast.parse(new_module['SOURCE'] + new_module['query_source']())
helper_node, = [node for node in old_ast.body if node.name == 'mv_stack_slot']
assert ast.dump(helper_node, include_attributes=False) == ast.dump(ast.parse(helper).body[0], include_attributes=False)
assert len(helper_node.body) == 1 and isinstance(helper_node.body[0], ast.Return)
return_expression = helper_node.body[0].value
seen = []


class SubstituteArgument(ast.NodeTransformer):
    def __init__(self, argument):
        self.argument = argument

    def visit_Name(self, node):
        return deepcopy(self.argument) if node.id == 'address' else node


class InlineOneHelper(ast.NodeTransformer):
    def visit_FunctionDef(self, node):
        if node.name == 'mv_stack_slot':
            return None
        return self.generic_visit(node)

    def visit_Call(self, node):
        if isinstance(node.func, ast.Name) and node.func.id == 'mv_stack_slot':
            assert len(node.args) == 1 and node.keywords == []
            argument, = node.args
            argument_text = ast.unparse(argument)
            assert argument_text in ('sp - 8', 'sp', 'address')
            # These actual arguments contain only local scalar reads and wrap
            # subtraction, with no calls, writes, checked operations or traps.
            assert all(isinstance(item, (ast.Name, ast.Load, ast.BinOp, ast.Sub, ast.Constant))
                       for item in ast.walk(argument))
            seen.append(argument_text)
            return SubstituteArgument(argument).visit(deepcopy(return_expression))
        return self.generic_visit(node)


expected = InlineOneHelper().visit(deepcopy(old_ast))
assert seen == ['sp - 8', 'sp', 'address', 'address']
assert ast.dump(expected, include_attributes=False) == ast.dump(new_ast, include_attributes=False)
assert len(old_ast.body) == 129 and len(new_ast.body) == 128

# Prove the helper itself remains identical under all u64 values. Inlining
# keeps the same addition then subtraction; the caller's sp-8 stays grouped.
import z3
argument = z3.BitVec('stack_slot_argument', 64)
old_value = (z3.BitVecVal(old_module['FIELDS']['MV_STACK'], 64) + argument
             - z3.BitVecVal(old_module['FIELDS']['MV_STACK_BASE'], 64))
new_value = (z3.BitVecVal(new_module['FIELDS']['MV_STACK'], 64) + argument
             - z3.BitVecVal(new_module['FIELDS']['MV_STACK_BASE'], 64))
solver = z3.Solver()
solver.add(old_value != new_value)
assert solver.check() == z3.unsat

report = {
    'schema': 'hepta.decoder-pure-helper-inline-relation.v1',
    'base': BASE,
    'passed': True,
    'whole_author_forward_and_inverse_bytes_equal': True,
    'whole_expanded_author_ast_equal_after_four_substitutions': True,
    'constants_and_generated_query_equal': True,
    'removed_helper': 'mv_stack_slot',
    'actual_arguments_in_original_order': seen,
    'function_counts': {'original': len(old_ast.body), 'current': len(new_ast.body)},
    'all_u64_arithmetic_equivalence': 'unsat',
    'original_author': pin(old), 'current_author': pin(new),
    'original_generated': pin(original(SOURCE)),
    'current_generated': pin((ROOT / SOURCE).read_bytes()),
    'compiler_limits_changed': False,
    'new_common_release_qualified': False,
}
(OUTPUT / 'SOURCE-RELATION.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
print(json.dumps(report, sort_keys=True))
