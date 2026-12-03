"""Explicit bounded-entry Slot field specialization; original helpers retained.

Only original f0 is replaced. Every other original function remains complete
and byte-identical as HIA data; new functions are private f0-reachable clones.
The original f0 length refusal dominates every clone. This author does not
claim identical finite-step interruptions at arbitrarily reduced VM budgets.
"""
from __future__ import annotations

import argparse
import ast
import copy
from hashlib import sha256
import json
from pathlib import Path
import sys

PINS = {
    'tools/generate_hia_slot_operations.py': (34503, '7c03f943e85748e2d7d4f9adc99eda9962a99ea0cc974649dfb8eebc6e31450c'),
    'tools/generate_hia_service_bootstrap_word.py': (12475, '1534cc1fadd055e2405a4194326da834b46939f0b0e0490b8ccd8c07ab5a8f46'),
    'hepta/hia_slot_operations_protocol.py': (5213, '8c729e19cf14084a4d1a09be261550f98a859efa4a6106ca7bae942af32863e7'),
    'examples/hia_bootstrap/slot_operations.hepta': (113306, 'd67c3102bc84c4cc266ade0106ab418876b70f7d85752908048517c91a4e4ee2'),
}
HELPERS = frozenset(('read_word', 'get', 'set'))
EXTENTS = {'s': 128, 'o': 96, 'w': 192}


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def shape(node):
    return ast.dump(node, include_attributes=False)


def nodes_shape(nodes):
    return shape(ast.Module(body=nodes, type_ignores=[]))


class _Index(ast.NodeTransformer):
    def __init__(self, value):
        self.value = value

    def visit_Name(self, node):
        if node.id == 'i':
            if not isinstance(node.ctx, ast.Load):
                raise ValueError('fixed loop has another index assignment')
            return ast.copy_location(ast.Constant(self.value), node)
        return node


def expanded(body, values):
    return [_Index(value).visit(copy.deepcopy(node)) for value in values for node in body]


def replace_pair(function, source, replacement, proof):
    expected = ast.parse(source).body
    if len(expected) != 2:
        raise ValueError('fixed loop expected exactly initialization and loop')
    matches = [i for i in range(len(function.body) - 1)
               if nodes_shape(function.body[i:i + 2]) == nodes_shape(expected)]
    if len(matches) != 1:
        raise ValueError('fixed complete loop differs in ' + function.name)
    before = copy.deepcopy(function)
    at = matches[0]
    function.body[at:at + 2] = replacement
    inverse = copy.deepcopy(function)
    inverse.body[at:at + len(replacement)] = expected
    if shape(inverse) != shape(before):
        raise ValueError('whole loop inverse differs in ' + function.name)
    proof.append({'function': function.name, 'body_offset': at,
                  'before': ast.unparse(ast.Module(body=expected, type_ignores=[])),
                  'after': ast.unparse(ast.Module(body=replacement, type_ignores=[])),
                  'whole_function_inverse': True})


class _Fields(ast.NodeTransformer):
    def __init__(self, function):
        self.function = function
        self.replacements = []
        self.inverse = {}

    def selected(self, node, kind, view, offset, value=None):
        if (not isinstance(view, ast.Name) or view.id not in EXTENTS
                or type(offset) is not int or not 0 <= offset <= EXTENTS[view.id] - 8):
            raise ValueError('word site exceeds fixed f0-admitted extent')
        args = [copy.deepcopy(view), ast.Constant(offset)]
        if value is not None:
            args.append(self.visit(copy.deepcopy(value)))
        call = ast.Call(ast.Name('word_store' if kind == 'set' else 'word_load', ast.Load()), args, [])
        replacement = ast.Expr(call) if kind == 'set' else call
        replacement = ast.copy_location(replacement, node)
        self.inverse[id(replacement)] = copy.deepcopy(node)
        self.replacements.append({'function': self.function, 'old_operation': kind,
                                  'view': view.id, 'offset': offset,
                                  'admitted_extent': EXTENTS[view.id],
                                  'before': ast.unparse(node), 'after': ast.unparse(replacement)})
        return replacement

    def visit_Call(self, node):
        if not (isinstance(node.func, ast.Name) and node.func.id in HELPERS):
            return self.generic_visit(node)
        if node.func.id == 'set':
            raise ValueError('a field store result is consumed')
        if len(node.args) != 2 or node.keywords:
            raise ValueError('fixed field read arity differs')
        view, index = node.args
        if not isinstance(index, ast.Constant) or type(index.value) is not int:
            raise ValueError('unexpanded or dynamic field read')
        offset = index.value if node.func.id == 'read_word' else index.value * 8
        return self.selected(node, node.func.id, view, offset)

    def visit_Expr(self, node):
        call = node.value
        if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == 'set'):
            return self.generic_visit(node)
        if len(call.args) != 3 or call.keywords:
            raise ValueError('fixed field write arity differs')
        view, index, value = call.args
        if (not isinstance(view, ast.Name) or view.id not in ('o', 'w')
                or not isinstance(index, ast.Constant) or type(index.value) is not int):
            raise ValueError('field write lacks constant mutable range')
        return self.selected(node, 'set', view, index.value * 8, value)


class _InverseFields(ast.NodeTransformer):
    def __init__(self, inverse):
        self.inverse = inverse

    def visit(self, node):
        if id(node) in self.inverse:
            return copy.deepcopy(self.inverse[id(node)])
        return super().visit(node)


class _Calls(ast.NodeTransformer):
    def __init__(self, names):
        self.names = names
        self.count = 0

    def visit_Call(self, node):
        if isinstance(node.func, ast.Name) and node.func.id in self.names:
            self.count += 1
            node.func.id = self.names[node.func.id]
        return self.generic_visit(node)


def admitted_views(functions, originals):
    """Prove clone resources remain the original f0-owned argument views."""
    signatures = {node.name: node.args.args for node in originals}
    rows = []
    for name, node in functions.items():
        if name in HELPERS:
            continue
        resources = {arg.arg: arg.annotation.id for arg in node.args.args
                     if arg.annotation.id in ('readbuf', 'mutbuf')}
        if any(view not in EXTENTS for view in resources):
            raise ValueError('clone has a resource outside the f0 view domain')
        if node.returns.id not in ('u32', 'u64'):
            raise ValueError('clone may return or replace a resource')
        for item in ast.walk(node):
            if (isinstance(item, ast.Name) and isinstance(item.ctx, ast.Store)
                    and item.id in resources):
                raise ValueError('clone rebinds an admitted argument view')
            if not isinstance(item, ast.Call) or not isinstance(item.func, ast.Name):
                continue
            callee = item.func.id
            if callee not in signatures:
                continue
            if callee in HELPERS:
                raise ValueError('a clone retains an unbounded helper call')
            parameters = signatures[callee]
            if len(item.args) != len(parameters) or item.keywords:
                raise ValueError('clone call arity differs')
            forwarded = {}
            for actual, formal in zip(item.args, parameters, strict=True):
                if formal.annotation.id not in ('readbuf', 'mutbuf'):
                    continue
                if (not isinstance(actual, ast.Name) or actual.id != formal.arg
                        or actual.id not in resources
                        or resources[actual.id] != formal.annotation.id):
                    raise ValueError('clone call changes a resource identity or permission')
                forwarded[formal.arg] = actual.id
            rows.append({'caller': name, 'callee': callee, 'views': forwarded})
    return rows


def build(root):
    root = Path(root).resolve(strict=True)
    from tools import generate_hia_slot_operations as original
    from tools import generate_hia_service_bootstrap_word as word
    from hepta.hia_agent_assembly import render_assembly, assemble_program
    from tools.generate_hia_selfhost import compact_authoring_cfg, total_scalar_functions
    captures = {path: (root / path).read_bytes() for path in PINS}
    if any((len(captures[path]), sha256(captures[path]).hexdigest()) != expected
           for path, expected in PINS.items()):
        raise ValueError('complete original author/source input differs')
    if (Path(original.__file__).resolve() != root / 'tools/generate_hia_slot_operations.py'
            or Path(word.__file__).resolve() != root / 'tools/generate_hia_service_bootstrap_word.py'):
        raise ValueError('executed original author is outside the fixed source')
    original_document = original.document(word_memory=True)
    original_raw = render_assembly(original_document).encode()
    if original_raw != captures['examples/hia_bootstrap/slot_operations.hepta']:
        raise ValueError('normal original author does not reproduce the retained whole HIA')
    original_nodes = ast.parse(original.source_program(word_memory=True)).body
    if len(original_nodes) != 31 or any(not isinstance(n, ast.FunctionDef) for n in original_nodes):
        raise ValueError('original whole function inventory differs')
    names = {node.name: 'f' + str(i) for i, node in enumerate(original_nodes)}
    functions = {n.name: copy.deepcopy(n) for n in original_nodes}
    first = ast.parse('if length(s) != 128 or length(o) != 96 or length(w) != 192:\n    return 4294967293\n').body[0]
    if shape(functions['slot_operations'].body[0]) != shape(first):
        raise ValueError('original first complete length refusal differs')
    loops = []
    request = ('i = 64\nwhile i < 128:\n'
               '    if read_word(s, i) != 0:\n        return 4294967293\n'
               '    i = i + 8\n')
    replace_pair(functions['slot_operations'], request,
                 expanded(ast.parse(request).body[1].body[:-1], range(64, 128, 8)), loops)
    zero = ('i = 0\nwhile i < 192:\n'
            '    if byte(w, i) != 0:\n        return 4294967293\n'
            '    i = i + 1\n')
    replace_pair(functions['initialize'], zero,
                 expanded(ast.parse('if word_load(w, i) != 0:\n    return 4294967293\n').body,
                          range(0, 192, 8)), loops)
    reserved = ('i = 13\nwhile i < 24:\n'
                '    if get(w, i) != 0:\n        return 0\n'
                '    i = i + 1\n')
    replace_pair(functions['valid_state'], reserved,
                 expanded(ast.parse(reserved).body[1].body[:-1], range(13, 24)), loops)
    checksum = ('i = 0\nwhile i < 24:\n'
                '    if i != 10:\n'
                '        value = ((value << 7) | (value >> 57)) ^ get(w, i)\n'
                '    i = i + 1\n')
    replace_pair(functions['checksum'], checksum,
                 expanded(ast.parse(checksum).body[1].body[0].body,
                          (i for i in range(24) if i != 10)), loops)
    fields = []
    for name, node in functions.items():
        if name in HELPERS:
            continue
        if any(isinstance(n, ast.Name) and n.id == 'i' for n in ast.walk(node)):
            raise ValueError('original finite loop index escaped its admitted range')
        before = copy.deepcopy(node)
        transform = _Fields(name)
        transformed = transform.visit(node)
        # Reverse the exact replacement object identities before copying any
        # AST: whole outer calls containing nested reads restore in one step.
        inverse = _InverseFields(transform.inverse).visit(transformed)
        if shape(inverse) != shape(before):
            raise ValueError('whole field-expression inverse differs in ' + name)
        transform = _Fields(name)
        functions[name] = transform.visit(copy.deepcopy(before))
        fields += transform.replacements
    if shape(functions['slot_operations'].body[0]) != shape(first):
        raise ValueError('f0 length refusal was modified')
    view_calls = admitted_views(functions, original_nodes)
    old_by_name = {n.name: n for n in original_nodes}
    dirty = {name for name, node in functions.items() if shape(node) != shape(old_by_name[name])}
    calls = {name: {n.func.id for n in ast.walk(node)
                    if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in names}
             for name, node in functions.items()}
    while True:
        following = dirty | {name for name, callees in calls.items() if callees & dirty}
        if following == dirty:
            break
        dirty = following
    if not 'slot_operations' in dirty or dirty & HELPERS:
        raise ValueError('bounded clone closure includes an arbitrary-entry helper')
    clone_names = {name: name + '_bounded_fields_v1' for name in functions
                   if name in dirty and name != 'slot_operations'}
    selected = []
    target = copy.deepcopy(functions['slot_operations'])
    _Calls(clone_names).visit(target)
    selected.append(target)
    for name, clone_name in clone_names.items():
        node = copy.deepcopy(functions[name])
        node.name = clone_name
        _Calls(clone_names).visit(node)
        selected.append(node)
    all_nodes = copy.deepcopy(original_nodes) + selected[1:]
    all_nodes[0] = selected[0]
    name_map = {node.name: 'f' + str(i) for i, node in enumerate(all_nodes)}
    if any(name_map[name] != value for name, value in names.items()):
        raise ValueError('an original function identity moved')
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id)
                  for node in all_nodes}
    total = total_scalar_functions(all_nodes)

    class BoundedSlotBuilder(word.WordContextBuilder):
        def expr(self, expression):
            if (isinstance(expression, ast.Call) and isinstance(expression.func, ast.Name)
                    and expression.func.id == 'word_store'):
                if (expression.keywords or len(expression.args) != 3
                        or not isinstance(expression.args[1], ast.Constant)
                        or type(expression.args[1].value) is not int
                        or not 0 <= expression.args[1].value < 1 << 64):
                    raise ValueError('bounded store lacks its exact literal range')
                # Evaluate the complete original set arguments exactly once.
                # Keep its first byte store before the whole-word store, so a
                # non-mutable view keeps the same first refusal and no write.
                view = self.expr(expression.args[0])
                if view[1] != 'mutbuf':
                    raise ValueError('bounded store is not a mutable view')
                offset = self.c(expression.args[1].value, 'usize')
                value = self.cast(self.expr(expression.args[2]), 'u64')
                self.op('buffer.store', [view, offset, self.cast(value, 'u8')])
                return self.op('buffer.store.u64.le', [view, offset, value])
            return super().expr(expression)

    generated = []
    for node in selected:
        builder = BoundedSlotBuilder(node, name_map, signatures, total)
        builder.statements(node.body)
        generated.append({'name': name_map[node.name],
                          'params': [builder.param(p) for p in builder.params],
                          'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
                          'entry': 'b0', 'blocks': builder.blocks})
    # The ordinary verifier needs every retained callee. Compaction changes
    # only a function's internal block parameters and forwarding edges; keep
    # its results solely for the newly authored functions, so the historical
    # arbitrary-entry functions stay complete and byte-identical.
    complete = copy.deepcopy(original_document)
    complete['functions'][0] = generated[0]
    complete['functions'].extend(generated[1:])
    compacted = compact_authoring_cfg(complete)
    result = copy.deepcopy(original_document)
    result['functions'][0] = compacted['functions'][0]
    result['functions'].extend(compacted['functions'][31:])
    if result['functions'][1:31] != original_document['functions'][1:]:
        raise ValueError('an original arbitrary-entry function changed')
    raw = render_assembly(result).encode()
    checked = assemble_program(raw)
    if checked.as_dict() != result:
        raise ValueError('full HIA canonical roundtrip differs')
    bounds = {'functions': len(result['functions']),
              'blocks': sum(len(f['blocks']) for f in result['functions']),
              'instructions': sum(len(b['ops']) for f in result['functions'] for b in f['blocks']),
              'maximum_block_args': max(len(b['params']) for f in result['functions'] for b in f['blocks']),
              'maximum_function_blocks': max(len(f['blocks']) for f in result['functions'])}
    if not (bounds['functions'] <= 128 and bounds['blocks'] <= 1536
            and bounds['instructions'] <= 8192 and bounds['maximum_block_args'] <= 16
            and bounds['maximum_function_blocks'] <= 256 and len(raw) <= 1 << 20):
        raise ValueError('original native compiler bounds exceeded')
    if any((root / path).read_bytes() != data for path, data in captures.items()):
        raise ValueError('original physical input changed while authoring')
    proof = {'schema': 'hepta.slot-bounded-fields.author.v1',
             'reference_inputs': {path: pin(data) for path, data in captures.items()},
             'old_hia': pin(original_raw), 'candidate_hia': pin(raw),
             'original_function_count': 31, 'original_nonentry_functions_unchanged': 30,
             'original_helper_identities': {name: names[name] for name in sorted(HELPERS)},
             'clone_names': {name: {'author_name': value, 'hia_name': name_map[value]}
                             for name, value in clone_names.items()},
             'f0_length_refusal_ast_sha256': sha256(shape(first).encode()).hexdigest(),
             'f0_admitted_extents': EXTENTS, 'loops': loops, 'fields': fields,
             'admitted_view_call_edges': view_calls,
             'first_byte_store_preserved_value_evaluated_once': True,
             'bounds': bounds, 'original_vm_step_budget': 4000000,
             'arbitrary_reduced_step_budget_equivalence': False,
             'runtime_qualification': False, 'native_qualification': False}
    return raw, proof


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    options = parser.parse_args()
    sys.path.insert(0, str(options.root.resolve(strict=True)))
    options.output.mkdir(mode=0o700, parents=True, exist_ok=False)
    raw, proof = build(options.root)
    (options.output / 'slot_operations_fields.hepta').write_bytes(raw)
    (options.output / 'author-report.json').write_text(json.dumps(proof, indent=2, sort_keys=True)+'\n')
    print(json.dumps({'status': 'SOURCE_ONLY', 'candidate': pin(raw), 'bounds': proof['bounds'],
                      'clones': len(proof['clone_names']), 'fields': len(proof['fields'])}), flush=True)


if __name__ == '__main__':
    main()
