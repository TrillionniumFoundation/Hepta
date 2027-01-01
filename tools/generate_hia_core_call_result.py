"""Record six call-interface diagnostics at retained whole-Core refusal sites.

Independent source candidate.  No default selector or acceptance rule changes.
The retained flow author and integer-only Core decoder remain dependencies.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from hepta import hia_core_call_result as result
from tools import generate_hia_core_flow_result as prior
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

# Entire original nonzero status inventory in each selected function.
EXPECTED_WRITES = {
    'callee': [0xfffffffa, 0xfffffff3],
    'call_instruction': [0xfffffff3, 0xfffffff3, 0xffffffef, 0xfffffff8,
                         0xfffffff9, 0xfffffff9],
}
SELECTED = {
    'callee': {
        0: (10, 0xfffffffa, 'identifier(w, name) == 0', 2),
        1: (11, 0xfffffff3, 'result == 18446744073709551615', 1),
    },
    'call_instruction': {
        0: (12, 0xfffffff3, 'count(w, args) != count(w, params)', 2),
        1: (13, 0xfffffff3, 'typ != formal and (formal != 15 or typ != 16)', 2),
        2: (14, 0xffffffef, '(typ == 13 or typ == 14) and previous == actual', 2),
        3: (15, 0xfffffff8,
            'cap(o, previous, 16) == cap(o, actual, 16) and (previous_formal == 16 or formal == 16)', 2),
    },
}

def _expression(text):
    return ast.parse(text, mode='eval').body

def _same(left, right):
    return ast.dump(left, include_attributes=False) == ast.dump(right, include_attributes=False)

def _call_annotation(reason):
    return ast.parse(f'value_record(w, o, {reason}, {result.NONE})').body[0]

def source_program():
    nodes = ast.parse(prior.source_program()).body
    functions = {node.name: node for node in nodes}
    if len(functions) != len(nodes) or not set(EXPECTED_WRITES).issubset(functions):
        raise ValueError('retained Core call function roster changed')
    for name, expected in EXPECTED_WRITES.items():
        fn = functions[name]
        before = deepcopy(fn)
        observed = []
        additions = []
        class Annotate(ast.NodeTransformer):
            def visit_If(self, node):
                for at, statement in enumerate(list(node.body)):
                    status = prior.status_write(statement)
                    if status is None:
                        continue
                    index = len(observed)
                    observed.append(status)
                    chosen = SELECTED[name].get(index)
                    if chosen is None:
                        continue
                    reason, wanted, predicate, length = chosen
                    if status != wanted or not _same(node.test, _expression(predicate)):
                        raise ValueError('original call refusal predicate changed')
                    if len(node.body) != length or at != 0:
                        raise ValueError('original call refusal statement order changed')
                    if length == 2 and not isinstance(node.body[1], ast.Return):
                        raise ValueError('original call refusal return changed')
                    annotation = _call_annotation(reason)
                    node.body.insert(1, annotation)
                    additions.append(ast.dump(annotation, include_attributes=False))
                return self.generic_visit(node)
        Annotate().visit(fn)
        if observed != expected or len(additions) != len(SELECTED[name]):
            raise ValueError('original complete call refusal inventory changed')
        class StripAdded(ast.NodeTransformer):
            def visit_Expr(self, node):
                if ast.dump(node, include_attributes=False) in additions:
                    return None
                return node
        if not _same(StripAdded().visit(deepcopy(fn)), before):
            raise ValueError('call annotation changed a retained algorithm statement')
    # Original value failures necessarily have an operand name.  New fixed
    # call messages deliberately carry no such name, including zero-arg calls.
    record = functions['value_record']
    old = ast.parse('value_span(w, o, 128, name)').body[0]
    found = [i for i, statement in enumerate(record.body) if _same(statement, old)]
    if len(found) != 1:
        raise ValueError('retained value message-name span moved')
    record.body[found[0]] = ast.If(test=_expression('reason <= 3'), body=[old], orelse=[])
    wrapper = functions.get('core_flow_result')
    if wrapper is None or nodes[0] is not wrapper:
        raise ValueError('retained result entry moved')
    old_scope = ast.parse('vset(o, 32, 6)').body[0]
    scope = [i for i, statement in enumerate(wrapper.body) if _same(statement, old_scope)]
    if len(scope) != 1:
        raise ValueError('retained result scope moved')
    wrapper.body[scope[0]] = ast.parse('vset(o, 32, 7)').body[0]
    wrapper.name = 'core_call_result'
    return ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[]))) + '\n'

def document():
    nodes = ast.parse(source_program()).body
    names = {node.name: 'f' + str(index) for index, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id)
                  for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name],
            'params': [builder.param(value) for value in builder.params],
            'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
            'entry': 'b0', 'blocks': builder.blocks})
    return compact_authoring_cfg({'schema': 'hepta.hia.program.v8',
                                  'module': 'core_call_result', 'functions': functions})

if __name__ == '__main__':
    target = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/core_call_result.hepta'
    target.write_text(render_assembly(document()))
    print(target.name, target.stat().st_size)
