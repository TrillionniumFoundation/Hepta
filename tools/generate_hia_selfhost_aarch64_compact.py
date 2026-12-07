"""Author a separate bounded A64 compiler with compact machine selection.

Only two machine selectors change. Adjacent literal instruction emissions are
represented by one private two-word author call that still invokes the original
emit4 twice in the same order. Semantic admission functions remain intact and
the original HIA limits remain mandatory. Memory-selector equivalence is
limited to the complete checked call domain: every actual caller supplies a
literal load, store, or address opcode. The new private selector rejects other
opcodes before emission, unlike the old internal helper's address-prefix path.
"""
from __future__ import annotations

import argparse
import ast
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
from tools import generate_hia_selfhost_aarch64 as original
from tools.hia_selfhost_aarch64_compact_codegen import SOURCE, PAIR_SOURCE

ROOT = Path(__file__).resolve().parents[1]


def memory_selector_domain(nodes):
    """Prove the complete author has only direct, valid literal mem opcodes."""
    sites = []
    for function in nodes:
        parents = {child: parent for parent in ast.walk(function)
                   for child in ast.iter_child_nodes(parent)}
        for node in ast.walk(function):
            if isinstance(node, ast.Name) and node.id == 'mem':
                call = parents.get(node)
                if (not isinstance(call, ast.Call) or call.func is not node
                        or len(call.args) != 6 or call.keywords
                        or not isinstance(call.args[2], ast.Constant)
                        or type(call.args[2].value) is not int
                        or call.args[2].value not in (139, 137, 141)):
                    raise ValueError('memory selector requires a closed literal-opcode call domain')
                sites.append({'caller': function.name, 'opcode': call.args[2].value,
                              'call': ast.unparse(call)})
    if not sites:
        raise ValueError('memory selector call domain is empty')
    return {'schema': 'hepta.hia.aarch64-compact-mem-precondition.v1',
            'all_calls_direct': True, 'all_opcodes_valid_literals': True,
            'valid_opcodes': [137, 139, 141], 'calls': sites,
            'outside_domain_effect_equivalence_claimed': False}


def inline_eight_byte_wrapper(nodes):
    """Expand only the retained one-call wrapper, with identical argument order."""
    expected = ast.parse('''def emit8(o:mutbuf, w:mutbuf, x:u64) -> u64:
    return emit_bytes(o, w, x, 8)
''').body[0]
    candidates = [node for node in nodes if node.name == 'emit8']
    if (len(candidates) != 1 or ast.dump(candidates[0], include_attributes=False)
            != ast.dump(expected, include_attributes=False)):
        raise ValueError('retained eight-byte wrapper is not the exact one-call definition')
    count = 0
    class Expand(ast.NodeTransformer):
        def visit_Call(self, node):
            nonlocal count
            self.generic_visit(node)
            if isinstance(node.func, ast.Name) and node.func.id == 'emit8':
                if len(node.args) != 3 or node.keywords:
                    raise ValueError('eight-byte wrapper has an unexpected caller')
                count += 1
                return ast.Call(func=ast.Name(id='emit_bytes', ctx=ast.Load()),
                                args=node.args + [ast.Constant(value=8)], keywords=[])
            return node
    result = [node for node in nodes if node.name != 'emit8']
    for node in result:
        Expand().visit(node)
    return result, {'function': 'emit8', 'expanded_calls': count,
                    'exact_original_body_ast_sha256': sha256(ast.dump(expected, include_attributes=False).encode()).hexdigest(),
                    'retained_effect_owner': 'emit_bytes', 'argument_evaluation_order_unchanged': True}


def literal_call(node):
    if (not isinstance(node, ast.Expr) or not isinstance(node.value, ast.Call)
            or not isinstance(node.value.func, ast.Name) or node.value.func.id != 'emit4'
            or len(node.value.args) != 3 or node.value.keywords):
        return None
    call = node.value
    if (not all(isinstance(arg, ast.Name) and arg.id == name
                for arg, name in zip(call.args[:2], ('o', 'w')))
            or not isinstance(call.args[2], ast.Constant)
            or type(call.args[2].value) is not int or not 0 <= call.args[2].value < 1 << 32):
        return None
    return call.args[2].value


def compact_literal_calls(nodes):
    """An exact source-level abbreviation; expand it independently to check it."""
    before = ast.dump(ast.Module(body=nodes, type_ignores=[]), include_attributes=False)
    count = 0
    functions = set()
    def sequence(body):
        nonlocal count
        result, at = [], 0
        while at < len(body):
            first = literal_call(body[at])
            second = literal_call(body[at + 1]) if at + 1 < len(body) else None
            if first is not None and second is not None:
                result.append(ast.Expr(value=ast.Call(func=ast.Name(id='a64_literal_pair', ctx=ast.Load()),
                    args=[ast.Name(id='o', ctx=ast.Load()), ast.Name(id='w', ctx=ast.Load()),
                          ast.Constant(value=first | (second << 32))], keywords=[])))
                count += 1
                at += 2
            else:
                node = body[at]
                for key in ('body', 'orelse'):
                    if hasattr(node, key):
                        setattr(node, key, sequence(getattr(node, key)))
                result.append(node)
                at += 1
        return result
    for node in nodes:
        old = count
        node.body = sequence(node.body)
        if count != old:
            functions.add(node.name)
    def expand(body):
        result = []
        for node in body:
            if (isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
                    and isinstance(node.value.func, ast.Name) and node.value.func.id == 'a64_literal_pair'):
                words = node.value.args[2].value
                for word in (words & 0xffffffff, words >> 32):
                    result.append(ast.Expr(value=ast.Call(func=ast.Name(id='emit4', ctx=ast.Load()),
                        args=[ast.Name(id='o', ctx=ast.Load()), ast.Name(id='w', ctx=ast.Load()),
                              ast.Constant(value=word)], keywords=[])))
            else:
                for key in ('body', 'orelse'):
                    if hasattr(node, key):
                        setattr(node, key, expand(getattr(node, key)))
                result.append(node)
        return result
    inverse = deepcopy(nodes)
    for node in inverse:
        node.body = expand(node.body)
    after = ast.dump(ast.Module(body=inverse, type_ignores=[]), include_attributes=False)
    if after != before:
        raise ValueError('literal-pair source abbreviation changed its original calls or ordering')
    return {'paired_calls': count, 'paired_functions': sorted(functions),
            'complete_expansion_ast_sha256': sha256(before.encode()).hexdigest(),
            'exact_original_emit4_calls_restored_by_expansion': True}


def document():
    text, old_proof = original.source_program()
    retained_functions = original._functions(text)
    replacements = original._functions(SOURCE)
    if set(replacements) != {'a64_constant', 'mem'}:
        raise ValueError('compact selector domain changed')
    functions = dict(retained_functions)
    functions.update(replacements)
    nodes = ast.parse('\n\n'.join(functions.values()) + '\n').body
    memory_domain = memory_selector_domain(nodes)
    retained = original.retained
    retained.strip_redundant_store_masks(nodes)
    retained.fold_authoring_literals(nodes)
    original._fold_a64_literal_shifts(nodes, set(old_proof['modified_functions']) | set(replacements))
    retained.fold_authoring_literals(nodes)
    nodes, inlined_wrapper = inline_eight_byte_wrapper(nodes)
    pairs = compact_literal_calls(nodes)
    nodes.extend(ast.parse(PAIR_SOURCE).body)
    names = retained._source_function_names(nodes)
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id) for node in nodes}
    total = retained.total_scalar_functions(nodes)
    output = []
    for node in nodes:
        builder = retained.Builder(node, names, signatures, total)
        builder.statements(node.body)
        output.append({'name': names[node.name], 'params': [builder.param(p) for p in builder.params],
                       'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
                       'entry': 'b0', 'blocks': builder.blocks})
    result = {'schema': 'hepta.hia.program.v9', 'module': 'selfhost_aarch64_compact', 'functions': output}
    result = retained.fold_single_use_authoring_casts(result)
    result = retained.compact_authoring_cfg(result)
    verify_program(result)
    counts = {'functions': len(result['functions']), 'blocks': sum(len(f['blocks']) for f in result['functions']),
              'operations': sum(len(b['ops']) for f in result['functions'] for b in f['blocks'])}
    proof = {'schema': 'hepta.hia.selfhost-aarch64-compact-author.v1', 'original_author_proof': old_proof,
             'retained_expanded_source_sha256': sha256(text.encode()).hexdigest(),
             'machine_selector_replacements': sorted(replacements),
             'memory_selector_precondition': memory_domain,
             'unchanged_function_source': {name: sha256(value.encode()).hexdigest()
                                           for name, value in retained_functions.items() if name not in replacements and name != 'emit8'},
             'inlined_wrapper': inlined_wrapper,
             'literal_pair_abbreviation': pairs, 'counts': counts, 'function_names': names,
             'limits': {'functions': 128, 'blocks': 1536, 'operations': 8192, 'source_bytes': 1048576,
                        'output_bytes': 1048576, 'workspace_bytes': 1048576},
             'native_execution_qualified': False, 'full_cold_qualified': False}
    if counts['functions'] > 128 or counts['blocks'] > 1536 or counts['operations'] > 8192:
        raise ValueError({'original_resource_budget_exceeded': counts, 'pairs': pairs})
    return result, proof


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'examples/hia_bootstrap/selfhost_aarch64_compact.hepta')
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    program, proof = document()
    raw = render_assembly(program).encode()
    if not 0 < len(raw) <= 1048576:
        raise ValueError('compact source exceeded the original one-MiB input budget')
    with args.output.open('xb') as f:
        f.write(raw)
    proof['assembly'] = {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}
    with args.report.open('x') as f:
        json.dump(proof, f, sort_keys=True, indent=2)
        f.write('\n')
    print(json.dumps({'counts': proof['counts'], 'assembly': proof['assembly'], 'pair_calls': proof['literal_pair_abbreviation']['paired_calls']}))


if __name__ == '__main__':
    main()
