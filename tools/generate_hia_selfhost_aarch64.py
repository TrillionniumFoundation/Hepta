"""Author the explicit AArch64-output HIA compiler from the retained Core owner.

This development tool preserves the complete scanner, type/effect/ownership
admission and declared resource limits. Architecture-specific functions are
replaced explicitly. The generated HIA compiler emits A64 instructions itself;
the Python author is never a runtime input to native-only compilation.
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_selfhost as retained
from tools.hia_selfhost_aarch64_codegen import source_program as machine_source
from tools.hia_selfhost_aarch64_shared_call import apply as typed_calls, PROFILE as TYPED_CALL_PROFILE

PROFILE = 'hepta.hia.selfhost-aarch64-author.v1'
RETAINED_EXPANDED_SHA256 = 'cd82b02a63c042f8d5ad53e3b57aab483bee3d1e846bfe5b77147a5ff665745f'


def _functions(text):
    nodes = ast.parse(text).body
    if any(not isinstance(node, ast.FunctionDef) for node in nodes):
        raise ValueError('the HIA author source must contain functions only')
    result = {node.name: ast.get_source_segment(text, node) for node in nodes}
    if len(result) != len(nodes):
        raise ValueError('duplicate HIA author function')
    return result


def source_program():
    # The target-qualified A64 profile remains borrowed-u32. A new x86-64 flat
    # ABI must not silently change its source, limits or qualification claim.
    base = retained.source_program(entry_profile="borrowed-u32-v95")
    if sha256(base.encode()).hexdigest() != RETAINED_EXPANDED_SHA256:
        raise ValueError('retained semantic/compiler owner changed; re-review the A64 port')
    original = _functions(base)
    functions = dict(original)
    extra = machine_source()
    for word, value in retained.W.items():
        extra = extra.replace('@' + word + '@', str(value))
    for key in ('FBASE', 'FSTRIDE', 'BBASE', 'BSTRIDE', 'VBASE', 'ARGS', 'FIXBASE',
                'RESULT_NAMES', 'CAPBASE', 'KBASE', 'CAPTMP', 'QBASE', 'ORIGINBASE',
                'BLOCKORIGIN', 'MAX_INSTRUCTIONS', 'MAX_CORE_NODES', 'MAX_RELOCATIONS',
                'MAX_RESULTS', 'CALL_BUDGET', 'RESULT_OUTPUTS', 'RESULT_RETURNED',
                'SCHEMA_STATE', 'CONST_VALUES', 'CONST_FLAGS'):
        extra = extra.replace(key, str(getattr(retained, key)))
    replacements = _functions(extra)
    functions.update(replacements)
    edited = set(replacements)
    semantic_changes = typed_calls(functions, call_opcode=retained.W['call'],
                                   function_base=retained.FBASE, function_stride=retained.FSTRIDE)
    edited.update(semantic_changes)

    def replace(name, before, after, *, count=1):
        text = functions[name]
        if text.count(before) != count:
            raise ValueError('retained architecture site changed: ' + name)
        functions[name] = text.replace(before, after)
        edited.add(name)

    # A64 object and flat output are explicit profiles. The old x86 exec
    # template is never reused for a different e_machine or silently selected.
    replace('compile', 'cli_begin(o, w)', 'return fail(w, 69)')
    replace('compile', 'cli_finish(o, w)', 'return fail(w, 69)')
    replace('parse_block',
            'emit_bytes(o, w, 567199958344, 5)\n            at = state_get32(w, 56)\n            emit4(o, w, 0)',
            'emit4(o, w, 3942645791 | (31 << 16) | (9 << 5))\n            at = owned_branch(o, w, 132)')
    replace('parse_block',
            'if byte(w, 48) == 2:\n                write4(o, at, state_get32(w, 56) - at - 4)',
            'owned_patch(o, w, at)')
    replace('edge', '        emit(o, w, 233)\n', '')
    replace('instruction',
            '            emit(o, w, 72)\n            emit(o, w, 184)\n            emit8(o, w, x)',
            '            a64_constant(o, w, 9, x)')
    replace('instruction', '                    emit(o, w, 233)\n', '')
    replace('instruction', '                    emit(o, w, 232)\n', '')
    replace('return_results', '        emit(o, w, 201)\n        emit(o, w, 195)',
            '        emit4(o, w, 2432697279)\n        emit4(o, w, 2831252477)\n        emit4(o, w, 3596551104)')
    replace('chain_drop_call', '    emit(o, w, 232)\n', '')
    replace('chain_instruction', 'emit_bytes(o, w, 13666632, 3)',
            'emit4(o, w, 2852127712 | (2 << 16) | 9)')
    replace('explicit_trap', 'emit_bytes(o, w, 2831, 2)', 'emit4(o, w, 3558866944)')
    replace('elf_begin', 'emit8(o, w, 4299030529)',
            'emit8(o, w, ' + str((1 << 32) | (183 << 16) | 1) + ')')
    replace('owned_elf_relocations', '<< 32) | 4)', '<< 32) | 283)')
    replace('owned_elf_relocations', 'emit8(o, w, 18446744073709551612)', 'emit8(o, w, 0)')

    # Remove only functions unreachable from the actual compiler entry. This
    # removes the refused x86 exec template and retains the original <=128
    # function resource ceiling without dropping a reachable semantic checker.
    calls = {name: {node.func.id for node in ast.walk(ast.parse(text))
                    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)}
             for name, text in functions.items()}
    # The retained Builder introduces guard_failure calls during lowering.
    reachable, pending = set(), ['compile', 'guard_failure']
    while pending:
        name = pending.pop()
        if name in reachable:
            continue
        reachable.add(name)
        pending.extend(sorted((calls[name] & functions.keys()) - reachable))
    removed = set(original) - reachable
    if not removed <= {'cli_begin', 'cli_to', 'cli_finish'}:
        raise ValueError('unexpected semantic function removed: ' + repr(sorted(removed)))
    ordered = [name for name in functions if name in reachable]
    if ordered[0] != 'compile' or not 1 <= len(ordered) <= 128:
        raise ValueError('A64 compiler exceeds the original function bound')

    data_owners = {'emit', 'emit4', 'emit8', 'emit_bytes', 'elf_begin', 'elf_finish',
                   'elf_section', 'align8', 'owned_elf_finish', 'owned_elf_relocations',
                   'exports_finish'}
    machine_owners = set(replacements) | {'parse_block', 'edge', 'instruction',
                    'return_results', 'chain_drop_call', 'chain_instruction', 'explicit_trap'}
    for name in ordered:
        if calls[name] & {'emit', 'emit4', 'emit8', 'emit_bytes', 'relocation', 'write4'}:
            if name not in data_owners | machine_owners:
                raise ValueError('unclassified machine/data emission owner: ' + name)
    for name in ordered:
        if name in original and name not in edited:
            assert functions[name] == original[name]
    text = '\n\n'.join(functions[name] for name in ordered) + '\n'
    proof = {'schema': PROFILE, 'retained_expanded_sha256': RETAINED_EXPANDED_SHA256,
             'a64_author_source_sha256': sha256(text.encode()).hexdigest(),
             'function_count': len(ordered), 'modified_functions': sorted(edited & reachable),
             'unchanged_functions': sorted((original.keys() & reachable) - edited),
             'removed_unreachable_functions': sorted(removed),
             'function_ast_sha256': {name: sha256(ast.dump(ast.parse(functions[name]),
                  include_attributes=False).encode()).hexdigest() for name in ordered},
             'output_target': 'aarch64-unknown-linux-gnu',
             'compiler_host_target': 'selected separately by the actual build',
             'profiles': ['flat-borrowed-entry', 'elf-scalar-exports'],
             'original_resource_limits_preserved': True,
             'semantic_extension': TYPED_CALL_PROFILE,
             'semantic_extension_functions': sorted(semantic_changes),
             'native_execution_qualified': False}
    return text, proof


def _fold_a64_literal_shifts(nodes, modified_functions):
    """Fold only proven total literal shifts in the new machine author.

    The retained compiler's caller inputs and resource counters are untouched.
    Shift operands must both be canonical u64 literals, with a count below 64;
    no checked failure, memory access, call or evaluation order is removed.
    """
    mask = (1 << 64) - 1

    class Fold(ast.NodeTransformer):
        def visit_BinOp(self, node):
            self.generic_visit(node)
            if (isinstance(node.op, (ast.LShift, ast.RShift))
                    and isinstance(node.left, ast.Constant)
                    and isinstance(node.right, ast.Constant)
                    and type(node.left.value) is int and type(node.right.value) is int
                    and 0 <= node.left.value <= mask and 0 <= node.right.value < 64):
                value = ((node.left.value << node.right.value) & mask
                         if isinstance(node.op, ast.LShift)
                         else node.left.value >> node.right.value)
                return ast.copy_location(ast.Constant(value=value), node)
            return node

    for node in nodes:
        if node.name in modified_functions:
            Fold().visit(node)


def document(*, compact=True):
    text, proof = source_program()
    nodes = ast.parse(text).body
    retained.strip_redundant_store_masks(nodes)
    retained.fold_authoring_literals(nodes)
    _fold_a64_literal_shifts(nodes, set(proof['modified_functions']))
    retained.fold_authoring_literals(nodes)
    names = retained._source_function_names(nodes)
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id)
                  for node in nodes}
    total_calls = retained.total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = retained.Builder(node, names, signatures, total_calls)
        builder.statements(node.body)
        functions.append({'name': names[node.name], 'params': [builder.param(value) for value in builder.params],
            'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
            'entry': 'b0', 'blocks': builder.blocks})
    result = {'schema': 'hepta.hia.program.v9', 'module': 'selfhost_aarch64', 'functions': functions}
    result = retained.fold_single_use_authoring_casts(result)
    if compact:
        result = retained.compact_authoring_cfg(result)
    return result, names, proof


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path,
                        default=ROOT / 'examples/hia_bootstrap/selfhost_aarch64.hepta')
    parser.add_argument('--report', type=Path)
    arguments = parser.parse_args()
    result, names, proof = document()
    raw = render_assembly(result).encode()
    arguments.output.write_bytes(raw)
    proof.update({'assembly_bytes': len(raw), 'assembly_sha256': sha256(raw).hexdigest(),
                  'functions': names,
                  'operations': sum(len(block['ops']) for fn in result['functions'] for block in fn['blocks']),
                  'blocks': sum(len(fn['blocks']) for fn in result['functions'])})
    if arguments.report:
        arguments.report.write_text(json.dumps(proof, sort_keys=True, indent=2) + '\n')
    print(json.dumps(proof, sort_keys=True))


if __name__ == '__main__':
    main()
