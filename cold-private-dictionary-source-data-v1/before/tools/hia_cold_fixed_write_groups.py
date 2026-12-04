"""Guard consecutive literal-offset writes in one exact cold driver policy.

The guard reads only the fixed buffer-view length. A successful guard implies
that every original eight-byte write is wholly in bounds; values are evaluated
once, immediately before their write, in the original order. The other branch
retains the complete original calls, including partial byte writes and the
first trap on a short view. This author transform introduces no new machine
operation, process cache, qualification input, or deadline.

This module alone grants no native qualification or performance result.
"""
import ast
import copy
from hashlib import sha256

ORIGINAL_POLICY_SHA256 = 'c6db79b56e2b7b391e0934bf4ab30daeb355ca9b1e72122277c6e83ff57d3ee5'
MAX_LITERAL_OFFSET = 4194296


def _call(statement, name):
    if not isinstance(statement, ast.Expr) or not isinstance(statement.value, ast.Call):
        return None
    call = statement.value
    if not isinstance(call.func, ast.Name) or call.func.id != name or len(call.args) != 3 or call.keywords:
        return None
    buffer, offset, value = call.args
    if not isinstance(buffer, ast.Name) or buffer.id not in ('w', 'o'):
        return None
    if not isinstance(offset, ast.Constant) or type(offset.value) is not int:
        return None
    if not 0 <= offset.value <= MAX_LITERAL_OFFSET:
        return None
    return buffer.id, offset.value, value


class _GroupWrites(ast.NodeTransformer):
    def __init__(self):
        self.groups = []
        self.function = None

    def visit_FunctionDef(self, node):
        # Preserve both established helper domains and their existing guards.
        if node.name in ('put', 'call'):
            return node
        old = self.function
        self.function = node.name
        node = self.generic_visit(node)
        self.function = old
        return node

    def generic_visit(self, node):
        node = super().generic_visit(node)
        for field, statements in ast.iter_fields(node):
            if not isinstance(statements, list) or not statements or not all(isinstance(s, ast.stmt) for s in statements):
                continue
            result, pending = [], []

            def flush():
                if len(pending) < 2:
                    result.extend(pending)
                else:
                    rows = [_call(s, 'put') for s in pending]
                    buffer = rows[0][0]
                    assert all(r[0] == buffer for r in rows)
                    extent = max(r[1] for r in rows) + 8
                    fast = copy.deepcopy(pending)
                    for statement in fast:
                        statement.value.func.id = 'word_store'
                    guard = ast.parse('length(' + buffer + ') >= ' + str(extent), mode='eval').body
                    result.append(ast.copy_location(ast.If(test=guard, body=fast,
                                                           orelse=copy.deepcopy(pending)), pending[0]))
                    self.groups.append({'function': self.function, 'buffer': buffer,
                                        'offsets': [r[1] for r in rows], 'minimum_extent': extent})
                pending.clear()

            for statement in statements:
                row = _call(statement, 'put')
                if row is None:
                    flush()
                    result.append(statement)
                else:
                    if pending and _call(pending[0], 'put')[0] != row[0]:
                        flush()
                    pending.append(statement)
            flush()
            setattr(node, field, result)
        return node


class _RestoreWrites(ast.NodeTransformer):
    def __init__(self):
        self.restored = 0

    def visit_If(self, node):
        node = self.generic_visit(node)
        if len(node.body) < 2 or len(node.body) != len(node.orelse):
            return node
        fast = [_call(s, 'word_store') for s in node.body]
        slow = [_call(s, 'put') for s in node.orelse]
        if not all(fast) or not all(slow):
            return node
        buffer = slow[0][0]
        if any(row[0] != buffer for row in fast + slow):
            raise ValueError('literal write group changed buffer or order')
        for a, b in zip(node.body, node.orelse):
            original = copy.deepcopy(a)
            original.value.func.id = 'put'
            if ast.dump(original, include_attributes=False) != ast.dump(b, include_attributes=False):
                raise ValueError('literal write group changed values or evaluation order')
        expected = ast.parse('length(' + buffer + ') >= ' + str(max(r[1] for r in slow) + 8), mode='eval').body
        if ast.dump(node.test, include_attributes=False) != ast.dump(expected, include_attributes=False):
            raise ValueError('literal write group extent differs')
        self.restored += 1
        return node.orelse


def original_source(candidate):
    if type(candidate) is not str:
        raise ValueError('literal write policy must be text')
    transformer = _RestoreWrites()
    tree = transformer.visit(ast.parse(candidate))
    original = ast.unparse(ast.fix_missing_locations(tree)) + '\n'
    if not transformer.restored or sha256(original.encode()).hexdigest() != ORIGINAL_POLICY_SHA256:
        raise ValueError('literal write policy does not restore the complete original')
    return original


def guarded_literal_write_groups(source):
    if type(source) is not str or sha256(source.encode()).hexdigest() != ORIGINAL_POLICY_SHA256:
        raise ValueError('complete original cold policy differs')
    tree = ast.parse(source)
    if ast.unparse(tree) + '\n' != source:
        raise ValueError('original cold policy is not canonical')
    transformer = _GroupWrites()
    changed = transformer.visit(tree)
    candidate = ast.unparse(ast.fix_missing_locations(changed)) + '\n'
    if not transformer.groups or original_source(candidate) != source:
        raise ValueError('literal write policy has no exact complete inverse')
    return candidate, transformer.groups
