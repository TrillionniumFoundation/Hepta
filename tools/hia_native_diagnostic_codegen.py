"""Attach native-owned structural observations to the unchanged policy AST.

The instrumentation writes only a reserved private trailer/table. Original
conditions, status values and return order are retained. Composition occurs
before this final authoring pass, so the three images share one protocol.
"""
from __future__ import annotations
import ast
from hepta.hia_core_diagnostic_protocol import (
    DIAGNOSTIC_MAGIC, DIAGNOSTIC_VERSION, TABLE_CAPACITY, TRAILER_BYTES,
)
from tools.generate_hia_core_json_frontend import KEYS

HELPERS = r'''
def diagnostic_get(o:mutbuf, offset:u64) -> u64:
    return get(o, length(o) - D_TRAILER + offset)

def diagnostic_put(o:mutbuf, offset:u64, value:u64) -> u64:
    put(o, length(o) - D_TRAILER + offset, value)
    return 0

def diagnostic_base(o:mutbuf) -> u64:
    return length(o) - D_TRAILER - D_TABLE - diagnostic_get(o, 96) * 8

def diagnostic_begin(s:readbuf, o:mutbuf, profile:u64) -> u64:
    capacity = ((length(s) + 1) >> 1) + 1
    if capacity > 262144:
        capacity = 262144
    reserve = D_TRAILER + D_TABLE + capacity * 8
    if length(o) < reserve + 128 + 65 * 48:
        return 0
    offset = 0
    while offset < D_TRAILER:
        put(o, length(o) - D_TRAILER + offset, 0)
        offset = offset + 8
    diagnostic_put(o, 0, D_MAGIC)
    diagnostic_put(o, 8, D_VERSION)
    diagnostic_put(o, 24, profile)
    diagnostic_put(o, 96, capacity)
    offset = 40
    while offset <= 80:
        diagnostic_put(o, offset, D_NONE)
        offset = offset + 8
    diagnostic_put(o, 128, D_NONE)
    diagnostic_put(o, 136, D_NONE)
    diagnostic_put(o, 144, D_NONE)
    return 1

def diagnostic_string(w:mutbuf, node:u64) -> u64:
    if kind(w, node) == 4:
        return node
    return D_NONE

def diagnostic_mark(w:mutbuf, o:mutbuf, node:u64, kind_id:u64) -> u64:
    diagnostic_put(o, 32, kind_id)
    diagnostic_put(o, 40, node)
    diagnostic_put(o, 64, D_NONE)
    diagnostic_put(o, 80, D_NONE)
    diagnostic_put(o, 88, 0)
    diagnostic_put(o, 128, D_NONE)
    if kind_id == 5 or kind_id == 6:
        diagnostic_put(o, 64, diagnostic_string(w, field(w, node, K_name)))
    return 0

def diagnostic_root(w:mutbuf, o:mutbuf) -> u64:
    diagnostic_mark(w, o, 0, 0)
    diagnostic_put(o, 48, D_NONE)
    diagnostic_put(o, 56, D_NONE)
    diagnostic_put(o, 136, D_NONE)
    diagnostic_put(o, 144, D_NONE)
    return 0

def diagnostic_function(w:mutbuf, o:mutbuf, fn:u64, index:u64) -> u64:
    diagnostic_mark(w, o, fn, 1)
    diagnostic_put(o, 48, diagnostic_string(w, field(w, fn, K_name)))
    diagnostic_put(o, 56, D_NONE)
    diagnostic_put(o, 136, index)
    diagnostic_put(o, 144, D_NONE)
    return 0

def diagnostic_block(w:mutbuf, o:mutbuf, block:u64, index:u64) -> u64:
    diagnostic_mark(w, o, block, 2)
    diagnostic_put(o, 56, diagnostic_string(w, field(w, block, K_id)))
    diagnostic_put(o, 144, index)
    return 0

def diagnostic_instruction(w:mutbuf, o:mutbuf, ins:u64, index:u64) -> u64:
    diagnostic_mark(w, o, ins, 3)
    diagnostic_put(o, 128, index)
    return 0

def diagnostic_duplicate(w:mutbuf, o:mutbuf, kind_id:u64) -> u64:
    diagnostic_put(o, 32, kind_id)
    previous = diagnostic_get(o, 72)
    if previous != D_NONE:
        diagnostic_put(o, 80, get(w, 64 + previous * 56 + 8))
    return 0

def diagnostic_related_name(w:mutbuf, o:mutbuf, name:u64) -> u64:
    if kind(w, name) == 4:
        count = diagnostic_get(o, 88)
        if count >= diagnostic_get(o, 96):
            diagnostic_put(o, 120, 1)
            return 0
        put(o, diagnostic_base(o) + D_TABLE + count * 8, name)
        diagnostic_put(o, 88, count + 1)
    return 0

def diagnostic_related(w:mutbuf, o:mutbuf, definition:u64) -> u64:
    if definition != D_NONE:
        diagnostic_related_name(w, o, field(w, definition, K_name))
    return 0

def diagnostic_arguments(w:mutbuf, o:mutbuf, ins:u64) -> u64:
    arg = child(w, field(w, ins, K_args))
    while arg != D_NONE:
        diagnostic_related_name(w, o, arg)
        arg = next_node(w, arg)
    return 0

def diagnostic_path(w:mutbuf, o:mutbuf, node:u64, offset:u64) -> u64:
    if node == D_NONE:
        return 0
    count = 0
    nodes = get(w, 8)
    while node != 0:
        if node >= nodes or count >= 64:
            diagnostic_put(o, 120, 1)
            return 0
        parent = get(w, 64 + node * 56 + 8)
        if parent >= nodes:
            diagnostic_put(o, 120, 1)
            return 0
        tag = kind(w, parent)
        value = node
        record_kind = 0
        if tag == 5:
            record_kind = 1
            value = 0
            child_node = child(w, parent)
            while child_node != node and child_node != D_NONE and value < nodes:
                child_node = next_node(w, child_node)
                value = value + 1
            if child_node != node:
                diagnostic_put(o, 120, 1)
                return 0
        else:
            if tag != 6:
                diagnostic_put(o, 120, 1)
                return 0
        put(o, diagnostic_base(o) + offset + count * 16, record_kind)
        put(o, diagnostic_base(o) + offset + count * 16 + 8, value)
        count = count + 1
        node = parent
    return count

def diagnostic_finish(w:mutbuf, o:mutbuf, status:u64) -> u64:
    diagnostic_put(o, 16, status)
    if status == 0 or diagnostic_get(o, 40) == D_NONE:
        diagnostic_put(o, 104, 0)
        diagnostic_put(o, 112, 0)
        diagnostic_put(o, 88, 0)
        return 0
    diagnostic_put(o, 104, diagnostic_path(w, o, diagnostic_get(o, 40), 0))
    diagnostic_put(o, 112, diagnostic_path(w, o, diagnostic_get(o, 80), 1024))
    return 0
'''

CORE_HELPERS = r'''
def diagnostic_children(w:mutbuf, o:mutbuf, definition:u64) -> u64:
    i = 0
    while i < get(o, 64):
        other = live_item(o, i)
        # The live table contains initialized definition records, even after
        # their loans end. Read only that record; a parent is not dereferenced.
        matching = choose(cap(o, other, 24) == definition, 1, 0)
        if active(o, other) & matching != 0:
            diagnostic_related(w, o, other)
        i = i + 1
    return 0

def diagnostic_root_loans(w:mutbuf, o:mutbuf, definition:u64) -> u64:
    diagnostic_related(w, o, definition)
    i = 0
    while i < get(o, 64):
        other = live_item(o, i)
        if other != definition and active(o, other) != 0 and cap(o, other, 16) == cap(o, definition, 16):
            diagnostic_related(w, o, other)
        i = i + 1
    return 0

def diagnostic_missing_edge(w:mutbuf, o:mutbuf, stamp:u64) -> u64:
    i = 0
    while i < get(o, 64):
        other = live_item(o, i)
        # Both fields belong to this initialized definition record. Integer
        # masks retain the full predicate without extra short-circuit blocks.
        missing = choose(cap(o, other, 32) == 0, 1, 0)
        missing = missing & choose(get(o, rec(o, other) + 80) != stamp, 1, 0)
        if active(o, other) & missing != 0:
            diagnostic_related(w, o, other)
        i = i + 1
    return 0
'''


def _statements(source):
    return ast.parse(source).body


def instrument_diagnostics(nodes, *, function_only=False, core=False):
    original_name = nodes[0].name
    shape_names = {'function_shape', 'check_function'}
    none = (1 << 64) - 1
    branch_contexts = {
        (function, ast.dump(ast.parse(condition, mode='eval').body)): context
        for function, condition, context in (
            ('guards', 'kind == 2', 'end_local_loan'),
            ('transfer',
             'active(o, name) != 0 and cap(o, name, 32) == 0 and get(o, rec(o, name) + 80) != stamp',
             'missing_edge'),
        )
    }

    class Observe(ast.NodeTransformer):
        def __init__(self, name):
            self.name = name
            self.refusal_context = None

        def visit_Call(self, node):
            node = self.generic_visit(node)
            if (self.name in {'function_shape', 'program_shape', 'core_admission'}
                    and isinstance(node.func, ast.Name) and node.func.id == 'length'
                    and len(node.args) == 1 and isinstance(node.args[0], ast.Name) and node.args[0].id == 'o'):
                return ast.copy_location(ast.Call(func=ast.Name(id='diagnostic_base', ctx=ast.Load()), args=node.args, keywords=[]), node)
            return node

        def visit_While(self, node):
            node = self.generic_visit(node)
            first = node.test.left.id if isinstance(node.test, ast.Compare) and isinstance(node.test.left, ast.Name) else None
            if first == 'fn' and self.name in {'program_shape', 'core_admission'}:
                node.body[:0] = _statements('diagnostic_function(w, o, fn, index - 1)')
                return [node, *_statements('diagnostic_root(w, o)')]
            if first == 'block' and self.name in shape_names:
                node.body[:0] = _statements('diagnostic_block(w, o, block, index)')
            if first == 'ins' and self.name in shape_names | {'check_block'}:
                node.body[:0] = _statements('diagnostic_instruction(w, o, ins, diagnostic_operation)')
                node.body += _statements('diagnostic_operation = diagnostic_operation + 1')
                return [*_statements('diagnostic_operation = 0'), node]
            if first == 'item' and self.name in {'parameters', 'definitions'}:
                node.body[:0] = _statements('diagnostic_mark(w, o, item, 5)')
            return node

        def visit_Assign(self, node):
            node = self.generic_visit(node)
            name = node.targets[0].id if len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) else None
            fn = 'fn' if self.name == 'check_function' else '0'
            restore = f'diagnostic_function(w, o, {fn}, diagnostic_get(o, 136))'
            if name == 'fields' and self.name == 'function_shape':
                return [*_statements(f'diagnostic_function(w, o, 0, {none})'), node]
            if name == 'fields' and self.name == 'program_shape':
                return [*_statements('diagnostic_root(w, o)'), node]
            if name in {'entry_index', 'queue'} and self.name in shape_names:
                return [*_statements(restore), node]
            if (name == 'block' and self.name in shape_names | {'function_body'}
                    and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name) and node.value.func.id == 'get'):
                return [node, *_statements('diagnostic_block(w, o, block, index)')]
            if name == 'term' and self.name in shape_names | {'function_body'}:
                return [node, *_statements('diagnostic_mark(w, o, term, 4)')]
            if isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name) and node.value.func.id == 'terminator' and self.name in shape_names:
                target = ast.unparse(node.value.args[1])
                return [*_statements(f'diagnostic_mark(w, o, {target}, 4)'), node]
            return node

        def visit_If(self, node):
            # Select the observation at its original authoring branch. No
            # duplicated runtime policy test is needed to identify that branch.
            previous = self.refusal_context
            context = branch_contexts.get((self.name, ast.dump(node.test)))
            if context is not None:
                assert not node.orelse
                self.refusal_context = context
            try:
                node = self.generic_visit(node)
            finally:
                self.refusal_context = previous
            calls = [v for v in ast.walk(node.test) if isinstance(v, ast.Call) and isinstance(v.func, ast.Name) and v.func.id == 'symbol']
            for call in calls:
                if len(call.args) != 6 or not isinstance(call.args[4], ast.Constant) or call.args[4].value != 1:
                    continue
                namespace = call.args[3].value if isinstance(call.args[3], ast.Constant) else None
                if self.name in shape_names and namespace == 2:
                    node.body[:0] = _statements('diagnostic_duplicate(w, o, 8)')
                if self.name == 'program_shape' and namespace == 1:
                    node.body[:0] = _statements('diagnostic_function(w, o, fn, index - 1)\ndiagnostic_duplicate(w, o, 7)')
            return node

        def visit_Return(self, node):
            node = self.generic_visit(node)
            if self.name in {'parameters', 'definitions'} and isinstance(node.value, ast.Constant):
                if node.value.value == 0:
                    return [*_statements('diagnostic_mark(w, o, diagnostic_saved_node, diagnostic_saved_kind)\ndiagnostic_put(o, 128, diagnostic_saved_operation)'), node]
                if node.value.value == 0xfffffff5:
                    return [*_statements('diagnostic_duplicate(w, o, 6)'), node]
            if self.name == 'symbol' and ast.unparse(node.value) == 'get(o, record + 16)':
                return [*_statements('if insert != 0:\n    diagnostic_put(o, 72, get(o, record + 8))'), node]
            return node

        def visit_Expr(self, node):
            node = self.generic_visit(node)
            call = node.value
            if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == 'put'
                    and len(call.args) == 3 and ast.unparse(call.args[0]) == 'o'
                    and isinstance(call.args[1], ast.Constant) and call.args[1].value == 0
                    and isinstance(call.args[2], ast.Constant) and call.args[2].value >= 0xffffffee):
                return node
            code = call.args[2].value
            extra = ''
            if self.name == 'value':
                extra = 'diagnostic_put(o, 64, diagnostic_string(w, name))\ndiagnostic_related_name(w, o, name)'
            elif self.name == 'owner_free':
                extra = 'diagnostic_related(w, o, definition)'
                if code == 0xfffffff8:
                    extra += '\ndiagnostic_related(w, o, other)'
            elif self.name == 'access':
                extra = 'diagnostic_related(w, o, definition)'
                if code == 0xfffffff8:
                    extra += '\ndiagnostic_children(w, o, definition)'
            elif self.name == 'borrow':
                extra = 'diagnostic_root_loans(w, o, source)'
            elif self.name == 'guards':
                if self.refusal_context == 'end_local_loan':
                    extra = ('if cap(o, name, 32) == 0:\n'
                             '    diagnostic_related(w, o, name)\n'
                             '    diagnostic_children(w, o, name)\n'
                             'else:\n'
                             '    diagnostic_arguments(w, o, ins)')
                else:
                    extra = 'diagnostic_arguments(w, o, ins)'
            elif self.name == 'finish_return' and code == 0xffffffee:
                extra = ('diagnostic_related(w, o, name)\n'
                         'diagnostic_related_name(w, o, origin)\n'
                         'diagnostic_related(w, o, parent)\n'
                         'diagnostic_children(w, o, name)')
            elif self.name == 'finish_return' and code in {0xfffffff8, 0xffffffef}:
                extra = 'diagnostic_root_loans(w, o, name)'
            elif self.name in {'local_types', 'instruction', 'call_instruction'}:
                extra = 'diagnostic_arguments(w, o, ins)'
            elif self.name == 'transfer' and code == 0xffffffef:
                extra = ('diagnostic_missing_edge(w, o, stamp)'
                         if self.refusal_context == 'missing_edge'
                         else 'diagnostic_root_loans(w, o, name)')
            return [*_statements(extra), node] if extra else node

    for node in nodes:
        name = node.name
        Observe(name).visit(node)
        if name in {'parameters', 'definitions'}:
            node.body[:0] = _statements('diagnostic_saved_node = diagnostic_get(o, 40)\ndiagnostic_saved_kind = diagnostic_get(o, 32)\ndiagnostic_saved_operation = diagnostic_get(o, 128)')
        if name == 'finish':
            node.body[:0] = _statements('diagnostic_mark(w, o, term, 4)')
    nodes[0].name = original_name + '_policy'
    wrapper = ast.parse(f'''def {original_name}(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if diagnostic_begin(s, o, {int(function_only)}) == 0:
        return 4294967293
    result = widen({nodes[0].name}(s, o, w))
    diagnostic_finish(w, o, result)
    return result
''').body[0]
    constants = {'D_NONE': none, 'D_TRAILER': TRAILER_BYTES, 'D_TABLE': TABLE_CAPACITY,
                 'D_MAGIC': DIAGNOSTIC_MAGIC, 'D_VERSION': DIAGNOSTIC_VERSION,
                 **{'K_' + name: 1 << index for index, name in enumerate(KEYS)}}

    class Expand(ast.NodeTransformer):
        def visit_Name(self, node):
            return ast.copy_location(ast.Constant(constants[node.id]), node) if node.id in constants else node

    helpers = Expand().visit(ast.parse(HELPERS + (CORE_HELPERS if core else ''))).body
    return ast.fix_missing_locations(ast.Module(body=[wrapper, *nodes, *helpers], type_ignores=[])).body
